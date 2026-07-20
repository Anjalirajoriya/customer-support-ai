"""
database.py — SQLite-backed conversation memory.
Stores every message (user + assistant) per session, and lets us pull
recent history back out to feed into the LLM as context.
"""

import sqlite3
import os
from datetime import datetime, timezone

DB_PATH = os.path.join(os.path.dirname(__file__), "chat_history.db")


def get_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS messages (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            session_id TEXT NOT NULL,
            role TEXT NOT NULL,
            content TEXT NOT NULL,
            agents_used TEXT,
            timestamp TEXT NOT NULL
        )
    """)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            email TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            created_at TEXT NOT NULL
        )
    """)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS auth_tokens (
            token TEXT PRIMARY KEY,
            user_id INTEGER NOT NULL,
            created_at TEXT NOT NULL,
            FOREIGN KEY (user_id) REFERENCES users(id)
        )
    """)
    conn.commit()
    conn.close()


def save_message(session_id, role, content, agents_used=None):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        """INSERT INTO messages (session_id, role, content, agents_used, timestamp)
           VALUES (?, ?, ?, ?, ?)""",
        (
            session_id,
            role,
            content,
            ",".join(agents_used) if agents_used else None,
            datetime.now(timezone.utc).isoformat(),
        ),
    )
    conn.commit()
    conn.close()


def get_recent_history(session_id, limit=10):
    """
    Returns the last `limit` messages for a session, oldest first,
    formatted as [{"role": "user"/"assistant", "content": str}, ...]
    ready to feed straight into an LLM messages list.
    """
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        """SELECT role, content FROM messages
           WHERE session_id = ?
           ORDER BY id DESC LIMIT ?""",
        (session_id, limit),
    )
    rows = cursor.fetchall()
    conn.close()

    history = [{"role": row["role"], "content": row["content"]} for row in rows]
    history.reverse()  # we fetched newest-first, flip to oldest-first for the LLM
    return history


def get_all_sessions():
    """Useful for an admin/analytics view later (Module 9 in the doc)."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT DISTINCT session_id FROM messages")
    rows = cursor.fetchall()
    conn.close()
    return [row["session_id"] for row in rows]


if __name__ == "__main__":
    # Quick manual test — run: python database/database.py
    init_db()
    save_message("test-session-1", "user", "What is your refund policy?")
    save_message("test-session-1", "assistant", "You have 30 days to return items.", agents_used=["billing"])
    save_message("test-session-1", "user", "And what about shipping?")

    history = get_recent_history("test-session-1")
    print("Conversation history:")
    for msg in history:
        print(f"  [{msg['role']}] {msg['content']}")

    print(f"\nAll sessions: {get_all_sessions()}")