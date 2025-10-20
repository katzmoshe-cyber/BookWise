import sqlite3
from pathlib import Path
from typing import List, Tuple

DB_PATH = Path("whatsapp.db")


def get_connection() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    conn = get_connection()
    try:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS messages (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                text TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
            """
        )
        conn.commit()
    finally:
        conn.close()


def add_text(text: str) -> int:
    conn = get_connection()
    try:
        cur = conn.execute("INSERT INTO messages (text) VALUES (?)", (text,))
        conn.commit()
        return cur.lastrowid
    finally:
        conn.close()


def search_text(query: str, limit: int = 20) -> List[Tuple[int, str]]:
    conn = get_connection()
    try:
        like = f"%{query}%"
        cur = conn.execute(
            "SELECT id, text FROM messages WHERE text LIKE ? ORDER BY id DESC LIMIT ?",
            (like, limit),
        )
        return [(row["id"], row["text"]) for row in cur.fetchall()]
    finally:
        conn.close()
