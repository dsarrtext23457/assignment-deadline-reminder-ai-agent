import sqlite3
from pathlib import Path
import os

DB_PATH = os.getenv("DATABASE_PATH", "data/assignments.db")

def connect():
    Path(DB_PATH).parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH, timeout=30)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    return conn

def init_db():
    with connect() as conn:
        conn.execute("""CREATE TABLE IF NOT EXISTS assignments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            subject TEXT,
            description TEXT,
            deadline TEXT NOT NULL,
            priority TEXT NOT NULL DEFAULT 'Medium',
            status TEXT NOT NULL DEFAULT 'Pending',
            chat_id TEXT,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        )""")
        conn.execute("""CREATE TABLE IF NOT EXISTS reminder_log (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            assignment_id INTEGER NOT NULL,
            reminder_type TEXT NOT NULL,
            sent_at TEXT DEFAULT CURRENT_TIMESTAMP,
            UNIQUE(assignment_id, reminder_type)
        )""")
        conn.execute("""CREATE TABLE IF NOT EXISTS settings (
            key TEXT PRIMARY KEY,
            value TEXT
        )""")

def add_assignment(title, subject, description, deadline, priority, chat_id=""):
    with connect() as conn:
        conn.execute("""INSERT INTO assignments
            (title, subject, description, deadline, priority, chat_id)
            VALUES (?, ?, ?, ?, ?, ?)""",
            (title, subject, description, deadline, priority, chat_id))

def list_assignments():
    with connect() as conn:
        rows = conn.execute("SELECT * FROM assignments ORDER BY deadline ASC").fetchall()
        return [dict(r) for r in rows]

def get_assignment(assignment_id):
    with connect() as conn:
        row = conn.execute("SELECT * FROM assignments WHERE id=?", (assignment_id,)).fetchone()
        return dict(row) if row else None

def update_assignment(assignment_id, **kwargs):
    allowed = {"title", "subject", "description", "deadline", "priority", "status", "chat_id"}
    fields = {k: v for k, v in kwargs.items() if k in allowed}
    if not fields:
        return
    sql = ", ".join(f"{key}=?" for key in fields)
    with connect() as conn:
        conn.execute(f"UPDATE assignments SET {sql} WHERE id=?",
                     (*fields.values(), assignment_id))
        if "deadline" in fields or fields.get("status") == "Pending":
            conn.execute("DELETE FROM reminder_log WHERE assignment_id=?", (assignment_id,))

def delete_assignment(assignment_id):
    with connect() as conn:
        conn.execute("DELETE FROM reminder_log WHERE assignment_id=?", (assignment_id,))
        conn.execute("DELETE FROM assignments WHERE id=?", (assignment_id,))

def get_setting(key, default=""):
    with connect() as conn:
        row = conn.execute("SELECT value FROM settings WHERE key=?", (key,)).fetchone()
        return row["value"] if row else default

def set_setting(key, value):
    with connect() as conn:
        conn.execute("INSERT INTO settings(key,value) VALUES(?,?) "
                     "ON CONFLICT(key) DO UPDATE SET value=excluded.value", (key, value))

def claim_reminder(assignment_id, reminder_type):
    with connect() as conn:
        cur = conn.execute("INSERT OR IGNORE INTO reminder_log(assignment_id,reminder_type) VALUES(?,?)",
                           (assignment_id, reminder_type))
        return cur.rowcount == 1
