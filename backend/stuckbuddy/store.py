"""SQLite storage for hint history and spaced-repetition state.

SQLite is a file, needs no server, and ships with Python: enough for a
single-user app. The schema is small on purpose.
"""

from __future__ import annotations

import sqlite3
import time
from pathlib import Path

from .scheduler import TopicCard

SCHEMA = """
CREATE TABLE IF NOT EXISTS hint_log (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    handle TEXT NOT NULL,
    problem_key TEXT NOT NULL,
    problem_name TEXT NOT NULL,
    level INTEGER NOT NULL,
    text TEXT NOT NULL,
    passed INTEGER NOT NULL,
    enforced INTEGER NOT NULL,
    created_at REAL NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_hint_handle ON hint_log(handle, created_at);

CREATE TABLE IF NOT EXISTS topic_card (
    handle TEXT NOT NULL,
    tag TEXT NOT NULL,
    ease REAL NOT NULL,
    interval_days REAL NOT NULL,
    repetitions INTEGER NOT NULL,
    due_at REAL NOT NULL,
    PRIMARY KEY (handle, tag)
);
"""


class Store:
    def __init__(self, path: Path | str):
        if str(path) != ":memory:":
            Path(path).parent.mkdir(parents=True, exist_ok=True)
        self.conn = sqlite3.connect(str(path), check_same_thread=False)
        self.conn.row_factory = sqlite3.Row
        self.conn.executescript(SCHEMA)

    # ---- hints ----

    def log_hint(self, handle: str, problem_key: str, problem_name: str, level: int, text: str,
                 passed: bool, enforced: bool) -> None:
        self.conn.execute(
            "INSERT INTO hint_log (handle, problem_key, problem_name, level, text, passed, enforced, created_at)"
            " VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (handle.lower(), problem_key, problem_name, level, text, int(passed), int(enforced), time.time()),
        )
        self.conn.commit()

    def hint_history(self, handle: str, limit: int = 50) -> list[dict]:
        rows = self.conn.execute(
            "SELECT * FROM hint_log WHERE handle = ? ORDER BY created_at DESC LIMIT ?",
            (handle.lower(), limit),
        ).fetchall()
        return [dict(r) for r in rows]

    # ---- spaced repetition ----

    def cards(self, handle: str) -> dict[str, TopicCard]:
        rows = self.conn.execute("SELECT * FROM topic_card WHERE handle = ?", (handle.lower(),)).fetchall()
        return {
            r["tag"]: TopicCard(r["tag"], r["ease"], r["interval_days"], r["repetitions"], r["due_at"])
            for r in rows
        }

    def save_card(self, handle: str, card: TopicCard) -> None:
        self.conn.execute(
            "INSERT INTO topic_card (handle, tag, ease, interval_days, repetitions, due_at)"
            " VALUES (?, ?, ?, ?, ?, ?)"
            " ON CONFLICT(handle, tag) DO UPDATE SET ease=excluded.ease,"
            " interval_days=excluded.interval_days, repetitions=excluded.repetitions, due_at=excluded.due_at",
            (handle.lower(), card.tag, card.ease, card.interval_days, card.repetitions, card.due_at),
        )
        self.conn.commit()
