"""Mile Zero worklist and exchange messages, and the server machine learning engine."""
import numpy as np, pytest
from prism import mz, mldl
from testapi import client, login, hdr  # noqa: F401

def test_flags_and_status():
    r = {"participant_id": "A", "viral_load": 5000, "cd4": 150, "art_adherence": 70}
    assert mz.status(r) == "action" and len(mz.flags(r)) == 3
    assert mz.status({"participant_id": "B", "viral_load": 300}) == "watch"
    assert mz.status({"participant_id": "C", "viral_load": 20, "cd4": 600, "art_adherence": 95}) == "stable"

def test_worklist_orders_by_score():
    recs = [{"participant_id": "A", "viral_load": 300}, {"participant_id": "B", "viral_load": 9000, "cd4": 100}, {"participant_id": "C", "viral_load": 10}]
    w = mz.worklist(recs); assert [x["participant_id"] for x in w["rows"]] == ["B", "A"]

def test_fhir_and_dhis2_have_no_names():
    b = mz.fhir_bundle({"participant_id": "A", "sex": "female", "viral_load": 40, "cd4": 500}, [{"date": "2026-12-01", "viral_load": 20}])
    assert b["resourceType"] == "Bundle" and len(b["entry"]) == 4
    v = mz.dhis2_valueset([{"viral_load": 20}, {"viral_load": 5000}, {"viral_load": None}], "202612", "OU1")
    d = {x["dataElement"]: x["value"] for x in v["dataValues"]}; assert d["DE_ON_ART"] == "3" and d["DE_VL_UNSUPPRESSED"] == "1"

def test_deliver_without_config_is_safe():
    assert mz.deliver("smartcare", {})[0] is False

def _toy(n=80, p=30, seed=1, signal=True):
    rng = np.random.default_rng(seed); y = np.array([0, 1] * (n // 2)); X = rng.normal(size=(n, p))
    if signal: X[:, 0] += 2.5 * y
    X = X.round(4).tolist(); X[3][2] = None; return X, y.tolist()

def test_compare_signal_beats_shuffled():
    X, y = _toy(); r = mldl.compare(X, y, repeats=1, permutations=3)
    best = max(r["results"], key=lambda m: m["auc"]); assert best["auc"] > 0.8 and best["auc"] > best["shuffled_mean"] + 0.1 and r["exploratory"]

def test_compare_needs_two_groups():
    with pytest.raises(ValueError): mldl.compare([[1, 2]] * 10, [0] * 10)

def test_groups_and_embed():
    X, y = _toy(); g = mldl.groups(X, [f"f{i}" for i in range(30)], y); assert g["top"][0]["feature"] == "f0"
    e = mldl.embed(X); assert len(e["embedding"]) == 80 and "memorisation" in e["warning"]

def test_api_worklist_visit_and_mldl(client):
    r, j = login(client, "researcher@demo.local"); h = hdr(j["token"])
    assert client.post("/api/demo/seed", headers=h, json={"n": 60}).status_code in (200, 403)
    w = client.get("/api/mz/worklist", headers=h).get_json(); assert "rows" in w
    s = client.get("/api/mz/systems", headers=h).get_json(); assert len(s) == 7 and not s[0]["configured"]
    X, y = _toy(); c = client.post("/api/mldl/groups", headers=h, json={"rows": X, "names": [f"f{i}" for i in range(30)], "y": y}); assert c.status_code == 200
    assert client.post("/api/mldl/compare", headers=h, json={"rows": X[:4], "y": [0, 1, 0, 1]}).status_code == 400
    assert client.post("/api/mz/visits", headers=h, json={"pid": "NOPE"}).status_code == 400


def test_identity_needs_admin_approved_code(client):
    _, a = login(client, "admin@demo.local"); ha = hdr(a["token"])
    _, c = login(client, "clinician@demo.local"); hc = hdr(c["token"])
    _, r = login(client, "researcher@demo.local"); hr = hdr(r["token"])
    client.post("/api/demo/seed", headers=ha, json={"n": 40})
    pid = client.get("/api/participants?limit=1", headers=ha).get_json()["rows"][0]["participant_id"]
    # no grant yet: refused and logged
    assert client.post("/api/mz/identity/" + pid, headers=hc, json={"code": "X", "reason": "visit"}).status_code == 403
    # only clinicians can request; researchers cannot open identity
    assert client.post("/api/mz/access/request", headers=hr, json={"reason": "x"}).status_code == 403
    assert client.post("/api/mz/access/request", headers=hc, json={"reason": "my clinic"}).status_code == 200
    assert client.post("/api/mz/access/request", headers=hc, json={"reason": "again"}).status_code == 400
    assert client.get("/api/mz/access", headers=hc).status_code == 403
    gid = client.get("/api/mz/access", headers=ha).get_json()[0]["id"]
    assert client.post("/api/mz/access/%d/approve" % gid, headers=hc, json={}).status_code == 403
    code = client.post("/api/mz/access/%d/approve" % gid, headers=ha, json={"days": 5}).get_json()["code"]
    assert client.post("/api/mz/identity/" + pid, headers=hc, json={"code": "WRONG", "reason": "visit"}).status_code == 403
    assert client.post("/api/mz/identity/" + pid, headers=hc, json={"code": code, "reason": ""}).status_code == 400
    assert client.post("/api/mz/identity/" + pid + "/save", headers=hc, json={"code": code, "reason": "add", "name": "Test Person", "phone": "0"}).status_code == 200
    d = client.post("/api/mz/identity/" + pid, headers=hc, json={"code": code, "reason": "clinic visit"}).get_json(); assert d["name"] == "Test Person"
    # research data never carries identity
    assert "Test Person" not in client.get("/api/participants?limit=200", headers=hr).get_data(as_text=True)
    lg = client.get("/api/mz/access/log", headers=ha).get_json(); assert any(x["ok"] == 1 for x in lg) and any(x["ok"] == 0 for x in lg)
    assert client.post("/api/mz/access/%d/revoke" % gid, headers=ha, json={}).status_code == 200
    assert client.post("/api/mz/identity/" + pid, headers=hc, json={"code": code, "reason": "clinic visit"}).status_code == 403
