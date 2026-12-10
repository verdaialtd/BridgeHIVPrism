"""Build docs/demodata.js: the precomputed analysis bundle and participant scorecards used by the static offline demo.
All data are generated (data_origin = generated). Run from the repository root: python tools/exportdemo.py"""
import sys, os, json
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "backend"))
from prism import synth, engine, catalogue, datadict, geodata
from prism.app import LEAD, DEMO_USERS, DEMO_PW

def main(n=1200, listed=300, out=None):
    df = synth.generate(n, seed=7); df = df[[c for c in df.columns if not c.startswith("_")]].copy(); df["data_origin"] = "generated"
    ivs = catalogue.DEFAULT_INTERVENTIONS
    res, models, X = engine.train(df, ivs, seed=0)
    clean = lambda r: {k: (None if (isinstance(v, float) and v != v) else v) for k, v in r.items()}
    people = {}
    for rec in df.head(listed).to_dict("records"):
        rec = clean(rec); sc = engine.score_record(models, rec, ivs)
        sc["eligibility"] = {i["code"]: catalogue.screen(rec, i) for i in ivs}
        people[rec["participant_id"]] = {"record": rec, "card": sc}
    res["scorecards"] = [{"id": s["id"], "state": s["state"], "xy": s["xy"]} for s in res["scorecards"]]
    res.pop("recommend", None)
    payload = {"lead": LEAD, "logins": [{"email": e, "role": r, "password": DEMO_PW} for e, n_, r in DEMO_USERS], "dictionary": datadict.dictionary_payload(),
               "geo": {c: {p: {d: list(v) for d, v in ds.items()} for p, ds in pr.items()} for c, pr in geodata.GEO.items() if c in geodata.ACTIVE_COUNTRIES}, "areas": geodata.AREAS, "area_types": geodata.AREA_TYPES,
               "development": geodata.DEVELOPMENT_LEVELS, "livelihoods": geodata.LIVELIHOODS, "interventions": ivs, "analytics": res, "people": people,
               "note": "All values are generated for demonstration. Metrics describe the generated data, not patients."}
    out = out or os.path.join(os.path.dirname(__file__), "..", "docs", "demodata.js")
    open(out, "w").write("window.PRISM_DEMO=" + json.dumps(payload, default=lambda o: None if o is None else str(o), separators=(",", ":")) + ";")
    print("wrote", os.path.abspath(out), round(os.path.getsize(out) / 1e6, 2), "MB")

if __name__ == "__main__":
    main()
