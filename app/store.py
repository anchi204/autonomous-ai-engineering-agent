"""Small SQLite persistence layer; each write is committed atomically."""
import json, sqlite3
from datetime import datetime, timezone
from app.config import DATABASE_PATH

def now():
    return datetime.now(timezone.utc).isoformat()

def connect():
    db = sqlite3.connect(DATABASE_PATH)
    db.row_factory = sqlite3.Row
    return db

def init_db():
    with connect() as db:
        db.executescript("""
        CREATE TABLE IF NOT EXISTS requests (
          id TEXT PRIMARY KEY, title TEXT NOT NULL, description TEXT NOT NULL,
          category TEXT NOT NULL, confidence REAL NOT NULL, status TEXT NOT NULL,
          requester TEXT NOT NULL, conversation TEXT NOT NULL, context TEXT NOT NULL,
          prd TEXT, investigation TEXT, created_at TEXT NOT NULL, updated_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS events (
          id INTEGER PRIMARY KEY AUTOINCREMENT, request_id TEXT NOT NULL,
          actor TEXT NOT NULL, action TEXT NOT NULL, detail TEXT NOT NULL,
          created_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS knowledge (
          id INTEGER PRIMARY KEY AUTOINCREMENT, kind TEXT NOT NULL,
          title TEXT NOT NULL, body TEXT NOT NULL, created_at TEXT NOT NULL
        );
        """)

def event(db, request_id, actor, action, detail):
    db.execute("INSERT INTO events(request_id,actor,action,detail,created_at) VALUES(?,?,?,?,?)",
               (request_id, actor, action, json.dumps(detail), now()))

def decode(row):
    if not row: return None
    item = dict(row)
    for key in ("conversation","context","prd","investigation"):
        if item.get(key):
            try: item[key] = json.loads(item[key])
            except (TypeError, ValueError): pass
    return item

def get_request(request_id):
    with connect() as db:
        return decode(db.execute("SELECT * FROM requests WHERE id=?", (request_id,)).fetchone())

def list_requests():
    with connect() as db:
        rows = db.execute("SELECT * FROM requests ORDER BY updated_at DESC").fetchall()
        return [decode(r) for r in rows]

def history(request_id):
    with connect() as db:
        rows = db.execute("SELECT * FROM events WHERE request_id=? ORDER BY id", (request_id,)).fetchall()
        return [{**dict(r), "detail": json.loads(r["detail"])} for r in rows]
