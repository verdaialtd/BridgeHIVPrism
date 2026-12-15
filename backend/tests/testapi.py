"""API, sign in, offline sign in support, approval, conflicts and roles."""
import os, pytest
os.environ["PRISM_SEED_DEMO_USERS"] = "1"
from prism.app import create_app

PW = "Prism!Demo2026"

@pytest.fixture()
def client(tmp_path):
    return create_app(str(tmp_path)).test_client()

def login(c, email="admin@demo.local", pw=PW):
    r = c.post("/api/login", json={"email": email, "password": pw}); return r, r.get_json()

def hdr(tok): return {"Authorization": "Bearer " + tok}

def test_login_and_protected(client):
    assert client.get("/api/participants").status_code == 401
    r, j = login(client); assert r.status_code == 200 and j["offline_days"] == 14
    assert client.get("/api/participants", headers=hdr(j["token"])).status_code == 200
    assert login(client, pw="wrong")[0].status_code == 401

def test_lockout_after_five_failures(client):
    for _ in range(5): login(client, "viewer@demo.local", "bad")
    assert login(client, "viewer@demo.local")[0].status_code == 429

def test_register_approve_refresh_revoke(client):
    assert client.post("/api/register", json={"name": "Ada", "email": "ada@x.org", "password": "weak"}).status_code == 400
    assert client.post("/api/register", json={"name": "Ada", "email": "ada@x.org", "password": "Str0ngPassword1"}).status_code == 200
    assert login(client, "ada@x.org", "Str0ngPassword1")[0].status_code == 403
    _, a = login(client)
    assert client.post("/api/users/ada@x.org", json={"action": "approve", "role": "clinician"}, headers=hdr(a["token"])).status_code == 200
    r, j = login(client, "ada@x.org", "Str0ngPassword1"); assert r.status_code == 200
    r2 = client.post("/api/refresh", json={"refresh": j["refresh"]}); assert r2.status_code == 200
    assert client.post("/api/refresh", json={"refresh": j["refresh"]}).status_code == 401  # rotated
    client.post("/api/users/ada@x.org", json={"action": "disable"}, headers=hdr(a["token"]))
    assert client.post("/api/refresh", json={"refresh": r2.get_json()["refresh"]}).status_code == 401

def test_viewer_cannot_import(client):
    _, j = login(client, "viewer@demo.local")
    r = client.post("/api/import/records", json={"records": [{"participant_id": "X1"}]}, headers=hdr(j["token"]))
    assert r.status_code == 403

def test_import_then_conflict_then_resolve(client):
    _, j = login(client); h = hdr(j["token"])
    r = client.post("/api/participants", json={"participant_id": "Z1", "age": 30, "cohort": "T", "sex": "female", "viral_load": 20, "cd4": 400, "data_origin": "real"}, headers=h)
    assert r.status_code in (200, 201)
    got = client.get("/api/participants/Z1?ws=real", headers=h).get_json()
    stale = "2000-01-01 00:00"
    r = client.post("/api/participants", json={"participant_id": "Z1", "age": 31, "base_updated_at": stale, "data_origin": "real"}, headers=h)
    cs = client.get("/api/conflicts", headers=h).get_json()
    assert cs and cs[0]["participant_id"] == "Z1" if "participant_id" in cs[0] else cs
    assert client.post("/api/conflicts/%d/resolve" % cs[0]["id"], json={"choice": "mine"}, headers=h).status_code == 200

def test_csv_import_dry_run_reports_unmapped(client):
    _, j = login(client); h = hdr(j["token"])
    csv = "Study ID,Age,Sex,CD4,mystery\nA1,30,F,400,x\n,31,M,300,y\n"
    r = client.post("/api/import/csv?dry=1", data=csv, headers={**h, "Content-Type": "text/csv"}).get_json()
    assert r["accepted"] == 1 and r["n_rejected"] == 1 and "mystery" in r["unmapped"]


def test_cors_local_and_unknown(client):
    r = client.get("/api/health", headers={"Origin": "http://localhost:5500"})
    assert r.headers.get("Access-Control-Allow-Origin") == "http://localhost:5500"
    r = client.get("/api/health", headers={"Origin": "https://evil.example"})
    assert "Access-Control-Allow-Origin" not in r.headers
    r = client.options("/api/login", headers={"Origin": "http://127.0.0.1:8765"})
    assert r.status_code == 204


def test_production_mode_has_no_demo_accounts(tmp_path, monkeypatch):
    monkeypatch.setenv("PRISM_SEED_DEMO_USERS", "0")
    monkeypatch.setenv("PRISM_ADMIN_EMAIL", "Lead@Example.org")
    monkeypatch.setenv("PRISM_ADMIN_PASSWORD", "a-long-private-passphrase")
    c = create_app(str(tmp_path)).test_client()
    assert login(c)[0].status_code == 401  # the public demo password must not work
    r, j = login(c, "lead@example.org", "a-long-private-passphrase")
    assert r.status_code == 200 and j["user"]["role"] == "admin"
