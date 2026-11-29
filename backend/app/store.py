import sqlite3, json, os
from pathlib import Path
from datetime import datetime, timezone

DB_PATH = Path(__file__).resolve().parents[1] / "scambreaker.db"

def connect():
    c = sqlite3.connect(DB_PATH)
    c.row_factory = sqlite3.Row
    return c

def init_db():
    with connect() as c:
        c.execute("""CREATE TABLE IF NOT EXISTS calls (
            call_id TEXT PRIMARY KEY, session_id TEXT NOT NULL, created_at TEXT NOT NULL,
            transcript TEXT NOT NULL, result_json TEXT NOT NULL)""")
        c.execute("CREATE INDEX IF NOT EXISTS idx_calls_session ON calls(session_id, created_at)")

def save_call(call_id, session_id, transcript, result):
    with connect() as c:
        c.execute("INSERT OR REPLACE INTO calls VALUES (?, ?, ?, ?, ?)",
                  (call_id, session_id, datetime.now(timezone.utc).isoformat(),
                   transcript, json.dumps(result, ensure_ascii=False)))

def get_call(call_id):
    with connect() as c:
        row = c.execute("SELECT * FROM calls WHERE call_id=?", (call_id,)).fetchone()
    if not row: return None
    return _row(row)

def get_session(session_id):
    with connect() as c:
        rows = c.execute("SELECT * FROM calls WHERE session_id=? ORDER BY created_at",
                         (session_id,)).fetchall()
    return [_row(r) for r in rows]

def _row(row):
    d = dict(row); d["result"] = json.loads(d.pop("result_json")); return d
