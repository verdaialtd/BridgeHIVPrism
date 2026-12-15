"""BRIDGE-HIV Prism API. Offline first: one process, one SQLite file, no cloud call anywhere. Run with run.py."""
import os, io, csv, re, json, time, hashlib, threading, secrets
import numpy as np, pandas as pd, joblib
from flask import Flask, request, jsonify, send_from_directory, Response, g
from itsdangerous import URLSafeTimedSerializer, BadSignature, SignatureExpired
from werkzeug.security import generate_password_hash, check_password_hash
from . import db, engine, synth, ingest, readiness, catalogue, datadict, geodata, mz, mldl
from .catalogue import DEFAULT_INTERVENTIONS, screen

ROLES = {  # permission sets
    "admin": {"read", "write", "import", "train", "catalogue", "users", "screen", "export", "sync"},
    "datamanager": {"read", "write", "import", "train", "export", "sync"},
    "researcher": {"read", "write", "train", "catalogue", "screen", "export"},
    "clinician": {"read", "write", "screen"},
    "viewer": {"read"}}
DEMO_USERS = [("admin@demo.local", "Demo Admin", "admin"), ("datamanager@demo.local", "Demo Data Manager", "datamanager"), ("researcher@demo.local", "Demo Researcher", "researcher"),
              ("clinician@demo.local", "Demo Clinician", "clinician"), ("viewer@demo.local", "Demo Viewer", "viewer")]
DEMO_PW = "Prism!Demo2026"
LEAD = {"name": "Dr Cynthia Lungu", "role": "Prototype Development Lead", "email": "c.lungu@verdaiaconsulting.com"}
LOCK_AFTER, LOCK_SECONDS = 5, 900
OFFLINE_DAYS = int(os.environ.get("PRISM_OFFLINE_DAYS", "14"))
PUBLIC = ("/api/login", "/api/health", "/api/meta", "/api/register", "/api/refresh")

def create_app(data_dir=None):
    root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    data_dir = data_dir or os.environ.get("PRISM_DATA", os.path.join(root, "data"))
    os.makedirs(os.path.join(data_dir, "analytics"), exist_ok=True)
    dbp = os.path.join(data_dir, "prism.sqlite"); db.init(dbp)
    secret = os.environ.get("PRISM_SECRET")
    if not secret:  # a random key kept beside the database so restarts keep sessions valid on this machine only
        kf = os.path.join(data_dir, "secret.key")
        if not os.path.exists(kf): open(kf, "w").write(secrets.token_hex(32))
        secret = open(kf).read().strip()
    ser = URLSafeTimedSerializer(secret, salt="prism")
    app = Flask(__name__, static_folder=None)
    state = {"bundles": {}, "models": {}, "lock": threading.Lock(), "fails": {}}
    static_dir = os.environ.get("PRISM_STATIC", os.path.join(root, "docs"))

    # ---------- helpers
    def q(sql, *a):
        with db.session(dbp) as c: return [dict(r) for r in c.execute(sql, a).fetchall()]
    def run(sql, *a):
        with db.session(dbp) as c: cur = c.execute(sql, a); return cur.lastrowid
    def log(action, detail=""):
        with db.session(dbp) as c: db.audit(c, getattr(g, "user", {}).get("email", "system"), action, detail)
    def need(perm):
        u = getattr(g, "user", None)
        if not u: return jsonify(error="Sign in required"), 401
        if perm not in ROLES.get(u["role"], set()): return jsonify(error="Your role cannot do this"), 403
    def interventions():
        rows = q("SELECT data FROM interventions")
        return [json.loads(r["data"]) for r in rows] or DEFAULT_INTERVENTIONS
    def participants(ws="all"):
        rows = q("SELECT data,origin FROM participants WHERE deleted=0")
        recs = [json.loads(r["data"]) for r in rows if ws in ("all", "") or r["origin"] == ws]
        return pd.DataFrame(recs) if recs else pd.DataFrame(columns=["participant_id"])
    def seed_users():
        if q("SELECT 1 FROM users LIMIT 1"): return
        if os.environ.get("PRISM_SEED_DEMO_USERS", "1") != "1":  # production: no demo accounts, one administrator from the environment
            ae, ap = os.environ.get("PRISM_ADMIN_EMAIL", "").strip().lower(), os.environ.get("PRISM_ADMIN_PASSWORD", "")
            if ae and len(ap) >= 12: run("INSERT OR IGNORE INTO users(email,name,role,pw_hash,created,status) VALUES(?,?,?,?,?,'active')", ae, os.environ.get("PRISM_ADMIN_NAME", "Administrator"), "admin", generate_password_hash(ap), db.now())
            return
        for e, n, r in DEMO_USERS: run("INSERT OR IGNORE INTO users(email,name,role,pw_hash,created,status) VALUES(?,?,?,?,?,'active')", e, n, r, generate_password_hash(DEMO_PW), db.now())
    def seed_demo(n=1500):
        df = synth.generate(n); df = df[[c for c in df.columns if not c.startswith("_")]]
        with db.session(dbp) as c:
            for r in df.to_dict("records"):
                r = {k: (None if (isinstance(v, float) and v != v) else v) for k, v in r.items()}; r["data_origin"] = "generated"
                c.execute("INSERT OR REPLACE INTO participants(pid,data,origin,created_by,created_at,updated_at) VALUES(?,?,?,?,?,?)", (r["participant_id"], json.dumps(r, default=str), "generated", "demo seed", db.now(), db.now()))
            db.audit(c, "system", "seed demo", "%d generated participants" % n)
    def bpath(ws, ext): return os.path.join(data_dir, "analytics", ws.replace("/", "") + "." + ext)
    def train(ws, seed=0):
        df = participants(ws)
        if len(df) < 5: raise ValueError("Add at least 5 participants to this workspace first")
        out, models, X = engine.train(df, interventions(), seed=seed)
        out["workspace"] = ws; out["data_origins"] = sorted(df["data_origin"].dropna().unique().tolist()) if "data_origin" in df else []
        json.dump(out, open(bpath(ws, "json"), "w"), default=lambda o: None if o is None else str(o))
        if models: joblib.dump(models, bpath(ws, "joblib"))
        state["bundles"][ws] = json.loads(open(bpath(ws, "json")).read()); state["models"][ws] = models
        return state["bundles"][ws]
    def bundle(ws):
        if ws in state["bundles"]: return state["bundles"][ws]
        if os.path.exists(bpath(ws, "json")):
            state["bundles"][ws] = json.load(open(bpath(ws, "json")))
            if os.path.exists(bpath(ws, "joblib")): state["models"][ws] = joblib.load(bpath(ws, "joblib"))
            return state["bundles"][ws]
        return None
    def ws():
        w = request.args.get("ws", "all"); return w if w in ("all", "generated", "real") else "all"
    def clean(rec): return {k: (None if (isinstance(v, float) and v != v) else v) for k, v in rec.items()}
    def upsert(recs, user, source):
        added = updated = 0
        with db.session(dbp) as c:
            for r in recs:
                pid = r["participant_id"]; old = c.execute("SELECT data FROM participants WHERE pid=?", (pid,)).fetchone()
                merged = {**(json.loads(old["data"]) if old else {}), **{k: v for k, v in r.items() if v is not None}}
                origin = merged.get("data_origin", "real")
                c.execute("INSERT INTO participants(pid,data,origin,created_by,created_at,updated_at) VALUES(?,?,?,?,?,?) ON CONFLICT(pid) DO UPDATE SET data=excluded.data, origin=excluded.origin, updated_at=excluded.updated_at, deleted=0",
                          (pid, json.dumps(merged, default=str), origin, user, db.now(), db.now()))
                updated += bool(old); added += not old
            db.audit(c, user, "upsert participants", "%s: %d new, %d updated" % (source, added, updated))
        return added, updated

    # ---------- cross origin access, so the browser page on GitHub Pages or another host can reach this server
    # PRISM_CORS_ORIGINS: comma separated list of page origins (for example https://verdaialtd.github.io). Local pages are always allowed.
    allowed_origins = [o.strip() for o in os.environ.get("PRISM_CORS_ORIGINS", "").split(",") if o.strip()]

    def origin_ok(o):
        return bool(o) and (o in allowed_origins or o.startswith(("http://localhost", "http://127.0.0.1")))

    @app.before_request
    def preflight():
        if request.method == "OPTIONS" and origin_ok(request.headers.get("Origin")):
            return app.make_response(("", 204))

    @app.after_request
    def cors(resp):
        o = request.headers.get("Origin")
        if origin_ok(o):
            resp.headers["Access-Control-Allow-Origin"] = o
            resp.headers["Vary"] = "Origin"
            resp.headers["Access-Control-Allow-Headers"] = "Authorization, Content-Type"
            resp.headers["Access-Control-Allow-Methods"] = "GET, POST, PUT, DELETE, OPTIONS"
        return resp

    # ---------- auth
    @app.before_request
    def authn():
        g.user = None
        h = request.headers.get("Authorization", "")
        if h.startswith("Bearer "):
            try:
                d = ser.loads(h[7:], max_age=12 * 3600); u = q("SELECT email,name,role,active,status FROM users WHERE email=?", d["e"])
                if u and u[0]["active"] and u[0]["status"] not in ("pending", "disabled"): g.user = u[0]
            except (BadSignature, SignatureExpired): pass
        if request.path.startswith("/api/") and request.path not in PUBLIC and not g.user:
            return jsonify(error="Sign in required"), 401

    @app.post("/api/login")
    def login():
        d = request.get_json(silent=True) or {}; email = str(d.get("email", "")).strip().lower(); now = time.time()
        f = state["fails"].get(email, [0, 0])
        if f[0] >= LOCK_AFTER and now < f[1]: return jsonify(error="Too many attempts. Try again in %d minutes." % int((f[1] - now) / 60 + 1)), 429
        u = q("SELECT * FROM users WHERE email=?", email)
        if u and u[0].get("status") == "pending" and check_password_hash(u[0]["pw_hash"], str(d.get("password", ""))): return jsonify(error="Your account is waiting for approval by an administrator."), 403
        if not u or not u[0]["active"] or u[0].get("status") in ("pending", "disabled") or not check_password_hash(u[0]["pw_hash"], str(d.get("password", ""))):
            n = f[0] + 1; state["fails"][email] = [n, now + LOCK_SECONDS if n >= LOCK_AFTER else 0]
            with db.session(dbp) as c: db.audit(c, email, "login failed")
            return jsonify(error="Wrong email or password"), 401
        state["fails"].pop(email, None)
        rt = secrets.token_urlsafe(32); run("INSERT INTO devices(email,token_hash,label,created,last_seen) VALUES(?,?,?,?,?)", email, hashlib.sha256(rt.encode()).hexdigest(), str(d.get("device", ""))[:60], db.now(), db.now())
        with db.session(dbp) as c: db.audit(c, email, "login")
        return jsonify(token=ser.dumps({"e": email}), refresh=rt, offline_days=OFFLINE_DAYS, server_time=db.now(), user={"email": email, "name": u[0]["name"], "role": u[0]["role"]}, permissions=sorted(ROLES[u[0]["role"]]))
    @app.post("/api/refresh")
    def refresh():
        d = request.get_json(silent=True) or {}; th = hashlib.sha256(str(d.get("refresh", "")).encode()).hexdigest(); r = q("SELECT * FROM devices WHERE token_hash=? AND revoked=0", th)
        if not r: return jsonify(error="Sign in again"), 401
        if time.mktime(time.strptime(r[0]["created"], "%Y-%m-%d %H:%M:%S")) < time.time() - OFFLINE_DAYS * 86400 and time.mktime(time.strptime(r[0]["last_seen"], "%Y-%m-%d %H:%M:%S")) < time.time() - OFFLINE_DAYS * 86400:
            return jsonify(error="This device was offline too long. Sign in again."), 401
        u = q("SELECT * FROM users WHERE email=?", r[0]["email"])
        if not u or not u[0]["active"] or u[0].get("status") in ("pending", "disabled"): return jsonify(error="Account is not active"), 403
        nt = secrets.token_urlsafe(32); run("UPDATE devices SET token_hash=?, last_seen=? WHERE id=?", hashlib.sha256(nt.encode()).hexdigest(), db.now(), r[0]["id"])  # rotate
        return jsonify(token=ser.dumps({"e": u[0]["email"]}), refresh=nt, offline_days=OFFLINE_DAYS, server_time=db.now(), user={"email": u[0]["email"], "name": u[0]["name"], "role": u[0]["role"]}, permissions=sorted(ROLES[u[0]["role"]]))
    @app.post("/api/register")
    def register():
        if os.environ.get("PRISM_ALLOW_REGISTRATION", "1") != "1": return jsonify(error="Self sign-up is switched off on this server. Ask an administrator."), 403
        d = request.get_json(silent=True) or {}; email = str(d.get("email", "")).strip().lower(); name = str(d.get("name", "")).strip()[:80]; pw = str(d.get("password", ""))
        if not re.match(r"^[^@\s]+@[^@\s]+\.[^@\s]+$", email): return jsonify(error="Enter a valid email address"), 400
        if len(pw) < 10 or pw.lower() == pw or not any(ch.isdigit() for ch in pw): return jsonify(error="Use at least 10 characters with an upper case letter and a number"), 400
        if len(name) < 2: return jsonify(error="Enter your name"), 400
        if q("SELECT 1 FROM users WHERE email=?", email): return jsonify(error="An account with this email already exists"), 409
        if q("SELECT COUNT(*) n FROM users WHERE status='pending'")[0]["n"] >= 50: return jsonify(error="Too many requests waiting. Try again later."), 429
        run("INSERT INTO users(email,name,role,pw_hash,active,created,status) VALUES(?,?,?,?,1,?,'pending')", email, name, "viewer", generate_password_hash(pw), db.now())
        with db.session(dbp) as c: db.audit(c, email, "register", "pending approval")
        return jsonify(ok=True, status="pending", message="Account created. An administrator must approve it before you can sign in.")
    @app.get("/api/users")
    def users_list():
        e = need("users")
        if e: return e
        return jsonify(q("SELECT email,name,role,status,created FROM users ORDER BY status='pending' DESC, email"))
    @app.post("/api/users/<email>")
    def users_set(email):
        e = need("users")
        if e: return e
        d = request.get_json(silent=True) or {}; role = d.get("role"); act = d.get("action")
        if act == "approve":
            if role not in ROLES: return jsonify(error="Choose a role"), 400
            run("UPDATE users SET status='active', active=1, role=? WHERE email=?", role, email)
        elif act == "disable":
            if email == g.user["email"]: return jsonify(error="You cannot disable yourself"), 400
            run("UPDATE users SET status='disabled', active=0 WHERE email=?", email); run("UPDATE devices SET revoked=1 WHERE email=?", email)
        elif act == "role" and role in ROLES: run("UPDATE users SET role=? WHERE email=?", role, email)
        else: return jsonify(error="Unknown action"), 400
        log("user " + act, email); return jsonify(ok=True)
    @app.get("/api/me")
    def me(): return jsonify(user=g.user, permissions=sorted(ROLES[g.user["role"]]))
    @app.get("/api/health")
    def health(): return jsonify(ok=True, time=db.now())
    @app.get("/api/meta")
    def meta():
        return jsonify(lead=LEAD, demo_logins=[{"email": e, "role": r, "password": DEMO_PW} for e, n, r in DEMO_USERS] if os.environ.get("PRISM_SEED_DEMO_USERS", "1") == "1" else [],
                       dictionary=datadict.dictionary_payload(), geo={c: geodata.GEO[c] for c in geodata.ACTIVE_COUNTRIES}, areas=geodata.AREAS, area_types=geodata.AREA_TYPES, development=geodata.DEVELOPMENT_LEVELS, livelihoods=geodata.LIVELIHOODS)

    # ---------- participants
    @app.get("/api/participants")
    def plist():
        e = need("read")
        if e: return e
        df = participants(ws()); s = request.args.get("q", "").lower(); lim = min(int(request.args.get("limit", 100)), 500); off = int(request.args.get("offset", 0))
        for col in ("cohort", "country", "data_origin"):
            v = request.args.get(col)
            if v and col in df: df = df[df[col] == v]
        if s and "participant_id" in df: df = df[df["participant_id"].astype(str).str.lower().str.contains(s)]
        cols = [c for c in ("participant_id", "data_origin", "cohort", "country", "district", "age", "sex", "viral_load", "cd4", "art_adherence", "years_on_art", "art_regimen", "facility") if c in df]
        return jsonify(total=len(df), rows=[clean(r) for r in df.iloc[off:off + lim][cols].to_dict("records")])
    @app.get("/api/participants/<pid>")
    def pget(pid):
        e = need("read")
        if e: return e
        r = q("SELECT data,updated_at FROM participants WHERE pid=? AND deleted=0", pid)
        return (jsonify({**json.loads(r[0]["data"]), "_updated_at": r[0]["updated_at"]}) if r else (jsonify(error="Not found"), 404))
    @app.post("/api/participants")
    def pcreate():
        e = need("write")
        if e: return e
        body = request.get_json(silent=True) or {}; base = body.pop("base_updated_at", None); body.pop("_updated_at", None)
        rec, errs, missing = datadict.validate_record(body)
        if "participant_id" not in rec: return jsonify(error="A participant code is required"), 400
        old = q("SELECT data,updated_at FROM participants WHERE pid=? AND deleted=0", rec["participant_id"])
        if old:
            theirs = json.loads(old[0]["data"]); diff = {k: v for k, v in rec.items() if k not in ("participant_id", "data_origin") and theirs.get(k) != v}
            if diff and (base is None or old[0]["updated_at"] > base):  # changed elsewhere since this device last saw it: keep both, ask a person
                cid = run("INSERT INTO conflicts(pid,mine,theirs,ts,user) VALUES(?,?,?,?,?)", rec["participant_id"], json.dumps(rec), json.dumps(theirs), db.now(), g.user["email"]); log("conflict", rec["participant_id"])
                return jsonify(ok=True, conflict=True, conflict_id=cid, participant_id=rec["participant_id"], message="This participant changed elsewhere. Both versions were kept for review.")
        rec.setdefault("data_origin", "real"); upsert([rec], g.user["email"], "form")
        return jsonify(ok=True, participant_id=rec["participant_id"], issues=errs, core_missing=missing)
    @app.delete("/api/participants/<pid>")
    def pdel(pid):
        e = need("import")
        if e: return e
        run("UPDATE participants SET deleted=1, delete_reason=?, updated_at=? WHERE pid=?", (request.args.get("reason", "")), db.now(), pid); log("delete participant", pid); return jsonify(ok=True)

    @app.get("/api/conflicts")
    def conflicts_list():
        e = need("write")
        if e: return e
        return jsonify([{**c, "mine": json.loads(c["mine"]), "theirs": json.loads(c["theirs"])} for c in q("SELECT * FROM conflicts WHERE status='open' ORDER BY id")])
    @app.post("/api/conflicts/<int:cid>/resolve")
    def conflicts_resolve(cid):
        e = need("import")
        if e: return e
        c = q("SELECT * FROM conflicts WHERE id=? AND status='open'", cid)
        if not c: return jsonify(error="Not found"), 404
        ch = (request.get_json(silent=True) or {}).get("choice")
        if ch == "mine": upsert([json.loads(c[0]["mine"])], g.user["email"], "conflict resolved (device version kept)")
        elif ch != "theirs": return jsonify(error="Choose mine or theirs"), 400
        run("UPDATE conflicts SET status='resolved', resolved_by=? WHERE id=?", g.user["email"], cid); log("conflict resolved", "%s %s" % (cid, ch)); return jsonify(ok=True)
    @app.post("/api/import/records")
    def import_records():
        e = need("write")
        if e: return e
        recs = []
        for r in (request.get_json(silent=True) or {}).get("records", [])[:20000]:
            clean_, errs, missing = datadict.validate_record(r)
            if "participant_id" in clean_: clean_.setdefault("data_origin", "real"); recs.append(clean_)
        a_, u_ = upsert(recs, g.user["email"], "batch upload"); return jsonify(ok=True, added=a_, updated=u_)

    # ---------- import
    @app.post("/api/import/csv")
    def import_csv():
        e = need("import")
        if e: return e
        text = request.get_data(as_text=True) if request.mimetype != "multipart/form-data" else request.files["file"].read().decode("utf-8-sig")
        rows = ingest.read_csv_text(text); mo = json.loads(request.args.get("mapping", "{}"))
        rep, acc = ingest.import_rows(rows, mo, request.args.get("strict") == "1", request.args.get("origin", "real"), request.args.get("source", "CSV upload"))
        if rep.get("ok") and request.args.get("dry") != "1": upsert(acc, g.user["email"], "csv import"); rep["saved"] = True
        else: rep["saved"] = False
        return jsonify(rep)
    @app.post("/api/import/fhir")
    def import_fhir():
        e = need("import")
        if e: return e
        recs = ingest.fhir_to_records(request.get_json(silent=True) or {}, salt=os.environ.get("PRISM_PSEUDO_SALT", ""))
        for r in recs: r.setdefault("data_origin", "real"); r.setdefault("data_source", "SmartCare FHIR")
        if request.args.get("dry") != "1": upsert(recs, g.user["email"], "fhir import")
        return jsonify(ok=True, records=len(recs), saved=request.args.get("dry") != "1")
    @app.post("/api/demo/seed")
    def demo_seed():
        e = need("import")
        if e: return e
        seed_demo(int(request.args.get("n", 1500))); return jsonify(ok=True)

    # ---------- catalogue
    @app.get("/api/interventions")
    def iv_list(): return jsonify(interventions())
    @app.post("/api/interventions")
    def iv_save():
        e = need("catalogue")
        if e: return e
        d = request.get_json(silent=True) or {}
        if not d.get("code") or not d.get("name"): return jsonify(error="Code and name are required"), 400
        d.setdefault("available", True); d.setdefault("eligibility", []); d.setdefault("cost_usd", 0)
        if not q("SELECT 1 FROM interventions LIMIT 1"):
            for i in DEFAULT_INTERVENTIONS: run("INSERT OR IGNORE INTO interventions(code,data) VALUES(?,?)", i["code"], json.dumps(i))
        run("INSERT INTO interventions(code,data) VALUES(?,?) ON CONFLICT(code) DO UPDATE SET data=excluded.data", d["code"], json.dumps(d)); log("catalogue save", d["code"]); return jsonify(ok=True)

    # ---------- analytics
    @app.get("/api/workspaces")
    def workspaces():
        df = participants("all"); out = []
        for w in ("all", "generated", "real"):
            n = len(df) if w == "all" else int((df.get("data_origin") == w).sum()) if "data_origin" in df else 0
            b = bundle(w); out.append({"id": w, "n": n, "trained_at": b["trained_at"] if b else None})
        return jsonify(out)
    @app.get("/api/readiness")
    def ready(): return jsonify(readiness.assess(participants(ws()), interventions()))
    @app.post("/api/models/train")
    def train_ep():
        e = need("train")
        if e: return e
        with state["lock"]:
            try: b = train(ws(), int(request.args.get("seed", 0)))
            except ValueError as ex: return jsonify(error=str(ex)), 400
        log("train", ws()); return jsonify(ok=True, trained_at=b["trained_at"], modelled=b["modelled"], notes=b["notes"])
    @app.get("/api/analytics")
    def analytics():
        b = bundle(ws())
        if not b: return jsonify(error="No analysis yet for this workspace. Train it first.", trained=False), 404
        sec = request.args.get("section")
        if sec: return jsonify(b.get(sec))
        return jsonify({k: v for k, v in b.items() if k not in ("scorecards", "recommend")})
    @app.get("/api/embedding")
    def embedding():
        b = bundle(ws()); return jsonify(b["scorecards"] if b else [])
    @app.get("/api/scorecard/<pid>")
    def scorecard(pid):
        e = need("read")
        if e: return e
        r = q("SELECT data FROM participants WHERE pid=? AND deleted=0", pid)
        if not r: return jsonify(error="Not found"), 404
        rec = json.loads(r[0]["data"]); ivs = interventions(); w = ws(); b = bundle(w); m = state["models"].get(w)
        res = {"participant": rec, "eligibility": {i["code"]: screen(rec, i) for i in ivs}}
        if m: res.update(engine.score_record(m, rec, ivs)); res["trained_at"] = b["trained_at"]
        else: res["note"] = "Response models are not available for this workspace yet."
        return jsonify(res)

    # ---------- machine and deep learning on uploaded datasets (server engine for the Analytics pages)
    def mlbody():
        b = request.get_json(silent=True) or {}
        if not isinstance(b.get("rows"), list) or not b["rows"]: raise ValueError("rows are required")
        if len(b["rows"]) > 5000 or len(b["rows"][0]) > 3000: raise ValueError("Dataset too large for one request (5000 rows, 3000 features)")
        return b
    @app.post("/api/mldl/compare")
    def mldl_compare():
        e = need("read")
        if e: return e
        try:
            b = mlbody(); r = mldl.compare(b["rows"], b["y"], repeats=int(b.get("repeats", 3)), seed=int(b.get("seed", 0)))
        except (ValueError, KeyError) as ex: return jsonify(error=str(ex)), 400
        log("mldl compare", "n=%d" % r["n"]); return jsonify(r)
    @app.post("/api/mldl/embed")
    def mldl_embed():
        e = need("read")
        if e: return e
        try: r = mldl.embed(mlbody()["rows"], seed=int((request.get_json(silent=True) or {}).get("seed", 0)))
        except (ValueError, KeyError) as ex: return jsonify(error=str(ex)), 400
        return jsonify(r)
    @app.post("/api/mldl/groups")
    def mldl_groups():
        e = need("read")
        if e: return e
        try: b = mlbody(); r = mldl.groups(b["rows"], b["names"], b["y"])
        except (ValueError, KeyError) as ex: return jsonify(error=str(ex)), 400
        return jsonify(r)

    # ---------- Mile Zero Point of Care
    @app.get("/api/mz/worklist")
    def mz_worklist():
        e = need("read")
        if e: return e
        df = participants(ws()); recs = [clean(r) for r in df.to_dict("records")] if len(df) else []
        return jsonify(mz.worklist(recs, limit=min(int(request.args.get("limit", 100)), 500)))
    @app.get("/api/mz/visits")
    def mz_visits():
        e = need("read")
        if e: return e
        pid = request.args.get("pid")
        return jsonify(q("SELECT * FROM visits WHERE pid=? ORDER BY date DESC, id DESC", pid) if pid else q("SELECT * FROM visits ORDER BY id DESC LIMIT 200"))
    @app.post("/api/mz/visits")
    def mz_visit_add():
        e = need("write")
        if e: return e
        b = request.get_json(silent=True) or {}; pid = str(b.get("pid", "")).strip()
        if not pid or not q("SELECT 1 FROM participants WHERE pid=? AND deleted=0", pid): return jsonify(error="Unknown participant code"), 400
        def num(k, lo, hi):
            v = b.get(k)
            if v in (None, ""): return None
            v = float(v)
            if not lo <= v <= hi: raise ValueError("%s is out of range" % k)
            return v
        try: vl, cd4, ad = num("viral_load", 0, 1e7), num("cd4", 0, 3000), num("adherence", 0, 100)
        except ValueError as ex: return jsonify(error=str(ex)), 400
        vid = run("INSERT INTO visits(pid,date,viral_load,cd4,adherence,note,user,ts) VALUES(?,?,?,?,?,?,?,?)", pid, b.get("date") or db.now()[:10], vl, cd4, ad, str(b.get("note", ""))[:500], g.user["email"], db.now())
        rec = json.loads(q("SELECT data FROM participants WHERE pid=?", pid)[0]["data"])
        for k, v in (("viral_load", vl), ("cd4", cd4), ("art_adherence", ad)):
            if v is not None: rec[k] = v
        upsert([rec], g.user["email"], "mile zero visit")
        for sysid in ("smartcare",):
            run("INSERT INTO outbox(system,kind,payload,user,ts) VALUES(?,?,?,?,?)", sysid, "fhir", json.dumps(mz.fhir_bundle(rec, [{"date": b.get("date"), "viral_load": vl, "cd4": cd4}])), g.user["email"], db.now())
        log("mz visit", pid); return jsonify(ok=True, id=vid)
    # Patient identity: separate table, never in the research data. A clinician needs a code approved by an administrator.
    def code_hash(c): return hashlib.sha256((c or "").strip().upper().encode()).hexdigest()
    def id_gate(pid, b, action):
        u = g.user
        if u["role"] not in ("clinician", "admin"): return None, (jsonify(error="Only clinicians can open patient details"), 403)
        code, why = str(b.get("code", "")), str(b.get("reason", "")).strip()[:200]
        gr = q("SELECT * FROM grants WHERE email=? AND status='approved' AND expires>=? AND code_hash=?", u["email"], db.now(), code_hash(code))
        ok = bool(gr) and len(why) >= 3
        run("INSERT INTO idlog(email,pid,reason,action,ok,ts) VALUES(?,?,?,?,?,?)", u["email"], pid, why, action, int(ok), db.now())
        if not gr: return None, (jsonify(error="The access code is not valid, has expired or was revoked"), 403)
        if len(why) < 3: return None, (jsonify(error="Give a short reason, for example: clinic visit"), 400)
        return gr[0], None
    @app.post("/api/mz/access/request")
    def mz_access_request():
        e = need("write")
        if e: return e
        if g.user["role"] != "clinician": return jsonify(error="Only clinicians can request access"), 403
        b = request.get_json(silent=True) or {}
        if q("SELECT 1 FROM grants WHERE email=? AND status='requested'", g.user["email"]): return jsonify(error="A request is already waiting for approval"), 400
        run("INSERT INTO grants(email,status,reason,requested) VALUES(?,?,?,?)", g.user["email"], "requested", str(b.get("reason", ""))[:200], db.now())
        log("mz access request", g.user["email"]); return jsonify(ok=True)
    @app.get("/api/mz/access")
    def mz_access():
        e = need("read")
        if e: return e
        if request.args.get("mine"): return jsonify(q("SELECT id,status,reason,requested,approved,expires FROM grants WHERE email=? ORDER BY id DESC LIMIT 5", g.user["email"]))
        e = need("users")
        if e: return e
        return jsonify(q("SELECT id,email,status,reason,requested,approved_by,approved,expires FROM grants ORDER BY id DESC LIMIT 200"))
    @app.post("/api/mz/access/<int:gid>/<act>")
    def mz_access_act(gid, act):
        e = need("users")
        if e: return e
        gr = q("SELECT * FROM grants WHERE id=?", gid)
        if not gr or act not in ("approve", "revoke"): return jsonify(error="Unknown request"), 404
        if act == "revoke":
            run("UPDATE grants SET status='revoked' WHERE id=?", gid); log("mz access revoke", str(gid)); return jsonify(ok=True)
        days = max(1, min(int((request.get_json(silent=True) or {}).get("days", 30)), 365))
        code = secrets.token_hex(4).upper()
        run("UPDATE grants SET status='approved',code_hash=?,approved_by=?,approved=?,expires=? WHERE id=?", code_hash(code), g.user["email"], db.now(), time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(time.time() + days * 86400)), gid)
        log("mz access approve", str(gid)); return jsonify(ok=True, code=code, days=days, note="Give this code to the clinician. It is shown once.")
    @app.get("/api/mz/access/log")
    def mz_access_log():
        e = need("users")
        if e: return e
        return jsonify(q("SELECT email,pid,reason,action,ok,ts FROM idlog ORDER BY id DESC LIMIT 300"))
    @app.post("/api/mz/identity/<pid>")
    def mz_identity(pid):
        e = need("read")
        if e: return e
        b = request.get_json(silent=True) or {}
        gr, err = id_gate(pid, b, "view")
        if err: return err
        rows = q("SELECT pid,name,phone,address,kin_name,kin_phone,updated FROM identity WHERE pid=?", pid)
        return jsonify(rows[0] if rows else {"pid": pid, "name": None})
    @app.post("/api/mz/identity/<pid>/save")
    def mz_identity_save(pid):
        e = need("write")
        if e: return e
        b = request.get_json(silent=True) or {}
        if not q("SELECT 1 FROM participants WHERE pid=? AND deleted=0", pid): return jsonify(error="Unknown participant code"), 400
        gr, err = id_gate(pid, b, "save")
        if err: return err
        f = {k: str(b.get(k, ""))[:200] for k in ("name", "phone", "address", "kin_name", "kin_phone")}
        run("INSERT OR REPLACE INTO identity(pid,name,phone,address,kin_name,kin_phone,updated,user) VALUES(?,?,?,?,?,?,?,?)", pid, f["name"], f["phone"], f["address"], f["kin_name"], f["kin_phone"], db.now(), g.user["email"])
        return jsonify(ok=True)
    @app.get("/api/mz/systems")
    def mz_systems():
        e = need("read")
        if e: return e
        out = mz.systems_status(); box = q("SELECT system, status, COUNT(*) n FROM outbox GROUP BY system, status")
        for s in out: s["queued"] = sum(x["n"] for x in box if x["system"] == s["id"] and x["status"] == "queued"); s["sent"] = sum(x["n"] for x in box if x["system"] == s["id"] and x["status"] == "sent")
        return jsonify(out)
    @app.post("/api/mz/outbox/flush")
    def mz_flush():
        e = need("sync")
        if e: return e
        sent = failed = 0
        for m in q("SELECT id,system,payload FROM outbox WHERE status='queued' ORDER BY id LIMIT 50"):
            ok, detail = mz.deliver(m["system"], json.loads(m["payload"]))
            if detail == "not configured": continue
            run("UPDATE outbox SET status=?, detail=?, sent=? WHERE id=?", "sent" if ok else "queued", detail, db.now() if ok else None, m["id"]); sent += ok; failed += (not ok)
        log("mz flush", "sent %d failed %d" % (sent, failed)); return jsonify(sent=sent, failed=failed)
    @app.get("/api/mz/fhir/<pid>")
    def mz_fhir(pid):
        e = need("read")
        if e: return e
        r = q("SELECT data FROM participants WHERE pid=? AND deleted=0", pid)
        if not r: return jsonify(error="Not found"), 404
        return jsonify(mz.fhir_bundle(json.loads(r[0]["data"]), q("SELECT date,viral_load,cd4 FROM visits WHERE pid=? ORDER BY id", pid)))
    @app.get("/api/mz/dhis2")
    def mz_dhis2():
        e = need("export")
        if e: return e
        df = participants(ws()); recs = [clean(r) for r in df.to_dict("records")] if len(df) else []
        return jsonify(mz.dhis2_valueset(recs, request.args.get("period", time.strftime("%Y%m")), request.args.get("orgUnit", "ORG_UNIT_ID")))

    # ---------- screening log and outcomes
    @app.post("/api/screenings")
    def scr_create():
        e = need("screen")
        if e: return e
        d = request.get_json(silent=True) or {}; pid, code = d.get("participant_id"), d.get("code")
        r = q("SELECT data FROM participants WHERE pid=?", pid); iv = next((i for i in interventions() if i["code"] == code), None)
        if not r or not iv: return jsonify(error="Unknown participant or intervention"), 400
        s = screen(json.loads(r[0]["data"]), iv); w = d.get("ws", "all"); m = state["models"].get(w if w in ("all", "generated", "real") else "all")
        sc = (engine.score_record(m, json.loads(r[0]["data"]))["scores"].get(code) if m and code in m["final"] else None) or {}
        sid = run("INSERT INTO screenings(pid,code,status,criteria,ml,dl,ens,mode,decision,notes,user,ts) VALUES(?,?,?,?,?,?,?,?,?,?,?,?)", pid, code, s["status"], json.dumps(s["criteria"]),
                  sc.get("ml"), sc.get("dl"), sc.get("ens"), d.get("mode", "clinical choice"), d.get("decision", "proposed"), d.get("notes", ""), g.user["email"], db.now())
        log("screening", "%s %s %s" % (pid, code, s["status"])); return jsonify(ok=True, id=sid, status=s["status"], criteria=s["criteria"])
    @app.get("/api/screenings")
    def scr_list():
        return jsonify(q("SELECT s.*, (SELECT response FROM outcomes o WHERE o.screening_id=s.id ORDER BY o.id DESC LIMIT 1) AS response FROM screenings s ORDER BY s.id DESC LIMIT 500"))
    @app.post("/api/outcomes")
    def out_create():
        e = need("screen")
        if e: return e
        d = request.get_json(silent=True) or {}
        if d.get("response") not in (0, 1) or not q("SELECT 1 FROM screenings WHERE id=?", d.get("screening_id")): return jsonify(error="A valid screening and a response of 0 or 1 are required"), 400
        run("INSERT INTO outcomes(screening_id,week,response,delta,notes,user,ts) VALUES(?,?,?,?,?,?,?)", d["screening_id"], d.get("week"), d["response"], d.get("delta"), d.get("notes", ""), g.user["email"], db.now())
        log("outcome", d["screening_id"]); return jsonify(ok=True)
    @app.get("/api/monitoring")
    def monitoring():
        rows = q("SELECT s.ens, s.mode, o.response FROM screenings s JOIN outcomes o ON o.screening_id=s.id WHERE s.ens IS NOT NULL")
        if not rows: return jsonify(n=0, note="No logged outcomes with a predicted score yet.")
        df = pd.DataFrame(rows); from sklearn.metrics import roc_auc_score
        bins = []
        for a, b in zip(np.linspace(0, 1, 6)[:-1], np.linspace(0, 1, 6)[1:]):
            m = df[(df.ens >= a) & (df.ens < b + (1e-9 if b >= 1 else 0))]
            bins.append({"lo": a, "hi": b, "n": len(m), "pred": engine.f4(m.ens.mean()) if len(m) else None, "obs": engine.f4(m.response.mean()) if len(m) else None})
        auc = engine.f4(roc_auc_score(df.response, df.ens)) if df.response.nunique() > 1 else None
        return jsonify(n=len(df), auc=auc, calibration=bins, randomised=int((df["mode"] == "randomised").sum()),
                       note="Only outcomes logged under randomised allocation are used for retraining, to avoid feedback loops.")

    # ---------- export, audit, users
    @app.get("/api/export/participants.csv")
    def export_csv():
        e = need("export")
        if e: return e
        df = participants(ws()); log("export", "%d rows" % len(df))
        return Response(df.to_csv(index=False), mimetype="text/csv", headers={"Content-Disposition": "attachment; filename=ParticipantsExport.csv"})
    @app.get("/api/audit")
    def audit_list():
        e = need("users")
        if e: return e
        return jsonify(q("SELECT * FROM audit ORDER BY id DESC LIMIT 200"))

    # ---------- offline sync (file based, last write wins)
    @app.get("/api/sync/export")
    def sync_export():
        e = need("sync")
        if e: return e
        since = request.args.get("since", "")
        rows = q("SELECT pid,data,origin,updated_at,deleted FROM participants WHERE updated_at>?", since)
        pkg = {"format": "prism-sync-1", "created": db.now(), "participants": [{"pid": r["pid"], "data": json.loads(r["data"]), "updated_at": r["updated_at"], "deleted": r["deleted"]} for r in rows],
               "screenings": q("SELECT * FROM screenings WHERE ts>?", since), "outcomes": q("SELECT * FROM outcomes WHERE ts>?", since)}
        log("sync export", "%d participants" % len(rows)); return jsonify(pkg)
    @app.post("/api/sync/import")
    def sync_import():
        e = need("sync")
        if e: return e
        p = request.get_json(silent=True) or {}
        if p.get("format") != "prism-sync-1": return jsonify(error="Not a Prism sync package"), 400
        took = skipped = 0
        with db.session(dbp) as c:
            for r in p.get("participants", []):
                old = c.execute("SELECT updated_at FROM participants WHERE pid=?", (r["pid"],)).fetchone()
                if old and old["updated_at"] >= r["updated_at"]: skipped += 1; continue
                c.execute("INSERT INTO participants(pid,data,origin,created_by,created_at,updated_at,deleted) VALUES(?,?,?,?,?,?,?) ON CONFLICT(pid) DO UPDATE SET data=excluded.data, origin=excluded.origin, updated_at=excluded.updated_at, deleted=excluded.deleted",
                          (r["pid"], json.dumps(r["data"]), r["data"].get("data_origin", "real"), "sync", r["updated_at"], r["updated_at"], r.get("deleted", 0))); took += 1
            db.audit(c, g.user["email"], "sync import", "%d taken, %d skipped (older)" % (took, skipped))
        return jsonify(ok=True, taken=took, skipped=skipped, rule="last write wins by updated_at")

    # ---------- static front end
    @app.get("/")
    def index(): return send_from_directory(static_dir, "index.html")
    @app.get("/<path:p>")
    def static_files(p):
        if p.startswith("api/"): return jsonify(error="Not found"), 404
        return send_from_directory(static_dir, p)

    seed_users()
    if os.environ.get("PRISM_AUTOSEED") == "1" and not q("SELECT 1 FROM participants LIMIT 1"): seed_demo(); train("generated")
    app.prism = {"train": train, "seed": seed_demo, "dbp": dbp}
    return app
