import os, json, sqlite3, time
from contextlib import contextmanager

SCHEMA = """
CREATE TABLE IF NOT EXISTS users(id INTEGER PRIMARY KEY, email TEXT UNIQUE NOT NULL, name TEXT, role TEXT NOT NULL, pw_hash TEXT NOT NULL, active INTEGER DEFAULT 1, created TEXT, status TEXT DEFAULT 'active');
CREATE TABLE IF NOT EXISTS devices(id INTEGER PRIMARY KEY, email TEXT NOT NULL, token_hash TEXT UNIQUE NOT NULL, label TEXT, created TEXT, last_seen TEXT, revoked INTEGER DEFAULT 0);
CREATE TABLE IF NOT EXISTS conflicts(id INTEGER PRIMARY KEY, pid TEXT NOT NULL, mine TEXT, theirs TEXT, ts TEXT, user TEXT, status TEXT DEFAULT 'open', resolved_by TEXT);
CREATE TABLE IF NOT EXISTS participants(pid TEXT PRIMARY KEY, data TEXT NOT NULL, origin TEXT, created_by TEXT, created_at TEXT, updated_at TEXT, deleted INTEGER DEFAULT 0, delete_reason TEXT);
CREATE TABLE IF NOT EXISTS interventions(code TEXT PRIMARY KEY, data TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS screenings(id INTEGER PRIMARY KEY, pid TEXT NOT NULL, code TEXT NOT NULL, status TEXT, criteria TEXT, ml REAL, dl REAL, ens REAL,
  mode TEXT, decision TEXT, notes TEXT, user TEXT, ts TEXT);
CREATE TABLE IF NOT EXISTS outcomes(id INTEGER PRIMARY KEY, screening_id INTEGER NOT NULL, week REAL, response INTEGER, delta REAL, notes TEXT, user TEXT, ts TEXT);
CREATE TABLE IF NOT EXISTS audit(id INTEGER PRIMARY KEY, ts TEXT, user TEXT, action TEXT, detail TEXT);
CREATE TABLE IF NOT EXISTS meta(k TEXT PRIMARY KEY, v TEXT);
CREATE TABLE IF NOT EXISTS visits(id INTEGER PRIMARY KEY, pid TEXT NOT NULL, date TEXT, viral_load REAL, cd4 REAL, adherence REAL, note TEXT, user TEXT, ts TEXT);
CREATE TABLE IF NOT EXISTS outbox(id INTEGER PRIMARY KEY, system TEXT NOT NULL, kind TEXT, payload TEXT, status TEXT DEFAULT 'queued', detail TEXT, user TEXT, ts TEXT, sent TEXT);
CREATE TABLE IF NOT EXISTS identity(pid TEXT PRIMARY KEY, name TEXT, phone TEXT, address TEXT, kin_name TEXT, kin_phone TEXT, updated TEXT, user TEXT);
CREATE TABLE IF NOT EXISTS grants(id INTEGER PRIMARY KEY, email TEXT NOT NULL, status TEXT DEFAULT 'requested', reason TEXT, code_hash TEXT, requested TEXT, approved_by TEXT, approved TEXT, expires TEXT);
CREATE TABLE IF NOT EXISTS idlog(id INTEGER PRIMARY KEY, email TEXT, pid TEXT, reason TEXT, action TEXT, ok INTEGER, ts TEXT);
CREATE INDEX IF NOT EXISTS ix_vis_pid ON visits(pid);
CREATE INDEX IF NOT EXISTS ix_part_origin ON participants(origin);
CREATE INDEX IF NOT EXISTS ix_scr_pid ON screenings(pid);
"""

def now(): return time.strftime("%Y-%m-%d %H:%M:%S")

def connect(path):
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    c = sqlite3.connect(path, timeout=30); c.row_factory = sqlite3.Row
    c.execute("PRAGMA journal_mode=WAL"); c.execute("PRAGMA foreign_keys=ON")
    return c

def init(path):
    c = connect(path); c.executescript(SCHEMA)
    try: c.execute("ALTER TABLE users ADD COLUMN status TEXT DEFAULT 'active'")
    except Exception: pass
    c.commit(); c.close()

@contextmanager
def session(path):
    c = connect(path)
    try:
        yield c; c.commit()
    except Exception:
        c.rollback(); raise
    finally:
        c.close()

def audit(c, user, action, detail=""):
    c.execute("INSERT INTO audit(ts,user,action,detail) VALUES(?,?,?,?)", (now(), user, action, str(detail)[:500]))

def get_meta(c, k, default=None):
    r = c.execute("SELECT v FROM meta WHERE k=?", (k,)).fetchone()
    return json.loads(r["v"]) if r else default

def set_meta(c, k, v):
    c.execute("INSERT INTO meta(k,v) VALUES(?,?) ON CONFLICT(k) DO UPDATE SET v=excluded.v", (k, json.dumps(v)))
