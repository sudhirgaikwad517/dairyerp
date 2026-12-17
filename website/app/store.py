"""Database of the website (SQLite, its own file: nothing is shared with the ERP)."""
import json
import os
import sqlite3
import threading
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone

from . import content

DATA_DIR = os.environ.get("WEBSITE_DATA", os.path.join(os.path.dirname(__file__), "..", "data"))
UPLOADS = os.path.join(DATA_DIR, "uploads")
IST = timezone(timedelta(hours=5, minutes=30))
_lock = threading.Lock()

SCHEMA = """
CREATE TABLE IF NOT EXISTS settings (key TEXT PRIMARY KEY, value TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS docs (
  id INTEGER PRIMARY KEY, kind TEXT NOT NULL, slug TEXT NOT NULL, data TEXT NOT NULL,
  sort INTEGER NOT NULL DEFAULT 0, active INTEGER NOT NULL DEFAULT 1,
  created_at TEXT NOT NULL, updated_at TEXT NOT NULL, UNIQUE (kind, slug));
CREATE TABLE IF NOT EXISTS leads (
  id INTEGER PRIMARY KEY, name TEXT NOT NULL, phone TEXT NOT NULL, business TEXT, type TEXT, products TEXT,
  quantity TEXT, area TEXT, message TEXT, page TEXT, source TEXT, status TEXT NOT NULL DEFAULT 'new',
  note TEXT, email_error TEXT, created_at TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS leads_phone ON leads (phone, created_at);
CREATE TABLE IF NOT EXISTS clicks (day TEXT, kind TEXT, n INTEGER NOT NULL, PRIMARY KEY (day, kind));
CREATE TABLE IF NOT EXISTS admins (username TEXT PRIMARY KEY, password TEXT NOT NULL, version INTEGER NOT NULL DEFAULT 1);
"""


def now() -> str:
    return datetime.now(IST).strftime("%Y-%m-%d %H:%M:%S")


def ago(**kw) -> str:
    return (datetime.now(IST) - timedelta(**kw)).strftime("%Y-%m-%d %H:%M:%S")


@contextmanager
def db():
    with _lock:
        c = sqlite3.connect(os.path.join(DATA_DIR, "website.db"))
        c.row_factory = sqlite3.Row
        try:
            yield c
            c.commit()
        finally:
            c.close()


def init() -> None:
    os.makedirs(UPLOADS, exist_ok=True)
    with db() as c:
        c.executescript(SCHEMA)
        first = not c.execute("SELECT 1 FROM settings LIMIT 1").fetchone()
        for k, v in content.SETTINGS.items():
            c.execute("INSERT OR IGNORE INTO settings VALUES (?, ?)", (k, v))
        if first:
            t = now()
            rows = [("product", x) for x in content.PRODUCTS] + [("supply", x) for x in content.SUPPLY] + \
                   [("guide", x) for x in content.GUIDES]
            for i, (kind, x) in enumerate(rows):
                x = dict(x)
                slug, active = x.pop("slug"), x.pop("active")
                c.execute("INSERT INTO docs (kind, slug, data, sort, active, created_at, updated_at) VALUES (?,?,?,?,?,?,?)",
                          (kind, slug, json.dumps(x, ensure_ascii=False), i, int(active), t, t))
            for i, (q, a) in enumerate(content.FAQS):
                c.execute("INSERT INTO docs (kind, slug, data, sort, active, created_at, updated_at) VALUES ('faq',?,?,?,1,?,?)",
                          (f"faq-{i + 1}", json.dumps({"name": q, "body": a}, ensure_ascii=False), i, t, t))


def settings() -> dict:
    with db() as c:
        return {r["key"]: r["value"] for r in c.execute("SELECT * FROM settings")}


def save_settings(values: dict) -> None:
    with db() as c:
        for k, v in values.items():
            c.execute("INSERT INTO settings VALUES (?, ?) ON CONFLICT (key) DO UPDATE SET value = excluded.value", (k, v))


def _doc(r) -> dict:
    return {**json.loads(r["data"]), "id": r["id"], "kind": r["kind"], "slug": r["slug"], "sort": r["sort"],
            "active": bool(r["active"]), "created_at": r["created_at"], "updated_at": r["updated_at"]}


def docs(kind: str, everything: bool = False) -> list:
    with db() as c:
        rows = c.execute("SELECT * FROM docs WHERE kind = ? AND (active = 1 OR ?) ORDER BY sort, id", (kind, everything))
        return [_doc(r) for r in rows]


def doc(doc_id: int):
    with db() as c:
        r = c.execute("SELECT * FROM docs WHERE id = ?", (doc_id,)).fetchone()
        return _doc(r) if r else None


def save_doc(doc_id, kind: str, slug: str, data: dict, sort: int, active: bool) -> int:
    body = json.dumps(data, ensure_ascii=False)
    with db() as c:
        if doc_id:
            c.execute("UPDATE docs SET slug=?, data=?, sort=?, active=?, updated_at=? WHERE id=?",
                      (slug, body, sort, int(active), now(), doc_id))
            return doc_id
        return c.execute("INSERT INTO docs (kind, slug, data, sort, active, created_at, updated_at) VALUES (?,?,?,?,?,?,?)",
                         (kind, slug, body, sort, int(active), now(), now())).lastrowid


def delete_doc(doc_id: int) -> None:
    with db() as c:
        c.execute("DELETE FROM docs WHERE id = ?", (doc_id,))
