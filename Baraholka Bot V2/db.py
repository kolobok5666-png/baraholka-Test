"""SQLite: схема, користувачі, теми, оголошення, чернетки."""

import json
from contextlib import asynccontextmanager
from datetime import datetime

import aiosqlite

from catalog import CATEGORIES
from config import DB_PATH


def now() -> str:
    return datetime.now().isoformat(timespec="seconds")


SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY,
    username TEXT,
    full_name TEXT,
    created_at TEXT NOT NULL,
    last_seen TEXT
);

CREATE TABLE IF NOT EXISTS categories (
    key TEXT PRIMARY KEY,
    title TEXT NOT NULL,
    sort INTEGER NOT NULL DEFAULT 0
);

CREATE TABLE IF NOT EXISTS subcategories (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    category_key TEXT NOT NULL,
    title TEXT NOT NULL,
    sort INTEGER NOT NULL DEFAULT 0,
    UNIQUE (category_key, title)
);

CREATE TABLE IF NOT EXISTS topics (
    chat_id INTEGER NOT NULL,
    thread_id INTEGER NOT NULL,
    name TEXT,
    category_key TEXT,
    updated_at TEXT,
    PRIMARY KEY (chat_id, thread_id)
);

CREATE TABLE IF NOT EXISTS ads (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    status TEXT NOT NULL DEFAULT 'draft',
    category_key TEXT,
    subcategory TEXT,
    title TEXT,
    description TEXT,
    price_kind TEXT,
    price_value INTEGER,
    city TEXT,
    delivery TEXT,
    contact_mode TEXT,
    contact_username TEXT,
    chat_id INTEGER,
    thread_id INTEGER,
    group_message_ids TEXT,
    created_at TEXT NOT NULL,
    updated_at TEXT,
    published_at TEXT,
    expires_at TEXT
);

CREATE TABLE IF NOT EXISTS ad_photos (
    ad_id INTEGER NOT NULL,
    file_id TEXT NOT NULL,
    position INTEGER NOT NULL,
    PRIMARY KEY (ad_id, position)
);

CREATE TABLE IF NOT EXISTS drafts (
    user_id INTEGER PRIMARY KEY,
    step TEXT,
    data TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS favorites (
    user_id INTEGER NOT NULL,
    ad_id INTEGER NOT NULL,
    created_at TEXT NOT NULL,
    PRIMARY KEY (user_id, ad_id)
);

CREATE TABLE IF NOT EXISTS admin_log (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    admin_id INTEGER,
    action TEXT,
    payload TEXT,
    created_at TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_ads_user ON ads(user_id, status);
CREATE INDEX IF NOT EXISTS idx_ads_status ON ads(status, expires_at);
CREATE INDEX IF NOT EXISTS idx_ads_published ON ads(chat_id, thread_id);
CREATE INDEX IF NOT EXISTS idx_topics_cat ON topics(chat_id, category_key);
CREATE INDEX IF NOT EXISTS idx_fav_user ON favorites(user_id);
"""


@asynccontextmanager
async def _connect():
    conn = await aiosqlite.connect(DB_PATH)
    conn.row_factory = aiosqlite.Row
    try:
        # WAL: читати можна одночасно з записом, менше блокувань.
        await conn.execute("PRAGMA journal_mode=WAL")
        await conn.execute("PRAGMA synchronous=NORMAL")
        await conn.execute("PRAGMA foreign_keys=ON")
        # Якщо база зайнята — чекати до 5 секунд, а не падати одразу.
        await conn.execute("PRAGMA busy_timeout=5000")
        yield conn
    finally:
        await conn.close()


async def init_db():
    async with _connect() as conn:
        await conn.executescript(SCHEMA)
        for sort, cat in enumerate(CATEGORIES, start=1):
            await conn.execute(
                "INSERT OR REPLACE INTO categories (key, title, sort) VALUES (?, ?, ?)",
                (cat["key"], cat["title"], sort),
            )
            for sub_sort, sub in enumerate(cat["subs"], start=1):
                await conn.execute(
                    "INSERT OR IGNORE INTO subcategories (category_key, title, sort) "
                    "VALUES (?, ?, ?)",
                    (cat["key"], sub, sub_sort),
                )
        await conn.commit()


async def upsert_user(user_id: int, username: str | None, full_name: str | None):
    async with _connect() as conn:
        await conn.execute(
            "INSERT INTO users (id, username, full_name, created_at, last_seen) "
            "VALUES (?, ?, ?, ?, ?) "
            "ON CONFLICT(id) DO UPDATE SET username=excluded.username, "
            "full_name=excluded.full_name, last_seen=excluded.last_seen",
            (user_id, username or "", full_name or "", now(), now()),
        )
        await conn.commit()


async def get_categories():
    async with _connect() as conn:
        cur = await conn.execute("SELECT key, title FROM categories ORDER BY sort")
        return await cur.fetchall()


async def get_subcategories(category_key: str):
    async with _connect() as conn:
        cur = await conn.execute(
            "SELECT title FROM subcategories WHERE category_key=? ORDER BY sort",
            (category_key,),
        )
        return [row["title"] for row in await cur.fetchall()]


async def replace_topics(chat_id: int, topics):
    """topics: список dict(thread_id, name, category_key)."""
    async with _connect() as conn:
        await conn.execute("DELETE FROM topics WHERE chat_id=?", (chat_id,))
        for topic in topics:
            await conn.execute(
                "INSERT INTO topics (chat_id, thread_id, name, category_key, updated_at) "
                "VALUES (?, ?, ?, ?, ?)",
                (
                    chat_id,
                    topic["thread_id"],
                    topic.get("name") or "",
                    topic.get("category_key"),
                    now(),
                ),
            )
        await conn.commit()


async def get_topics(chat_id: int):
    async with _connect() as conn:
        cur = await conn.execute(
            "SELECT thread_id, name, category_key FROM topics "
            "WHERE chat_id=? ORDER BY thread_id",
            (chat_id,),
        )
        return await cur.fetchall()


async def get_topic(chat_id: int, thread_id: int):
    async with _connect() as conn:
        cur = await conn.execute(
            "SELECT thread_id, name, category_key FROM topics "
            "WHERE chat_id=? AND thread_id=?",
            (chat_id, thread_id),
        )
        return await cur.fetchone()


async def find_topic_for_category(chat_id: int, category_key: str):
    async with _connect() as conn:
        cur = await conn.execute(
            "SELECT thread_id, name, category_key FROM topics "
            "WHERE chat_id=? AND category_key=? LIMIT 1",
            (chat_id, category_key),
        )
        return await cur.fetchone()


async def create_ad(data: dict) -> int:
    delivery = data.get("delivery")
    if isinstance(delivery, list):
        delivery = ", ".join(delivery)
    async with _connect() as conn:
        cur = await conn.execute(
            "INSERT INTO ads (user_id, status, category_key, subcategory, title, "
            "description, price_kind, price_value, city, delivery, contact_mode, "
            "contact_username, created_at) "
            "VALUES (?, 'draft', ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (
                data["user_id"],
                data.get("category_key"),
                data.get("subcategory"),
                data.get("title"),
                data.get("description"),
                data.get("price_kind"),
                data.get("price_value"),
                data.get("city"),
                delivery,
                data.get("contact_mode"),
                data.get("contact_username"),
                now(),
            ),
        )
        ad_id = cur.lastrowid
        for position, file_id in enumerate(data.get("photos") or []):
            await conn.execute(
                "INSERT INTO ad_photos (ad_id, file_id, position) VALUES (?, ?, ?)",
                (ad_id, file_id, position),
            )
        await conn.commit()
        return ad_id


async def mark_ad_published(ad_id: int, chat_id: int, thread_id: int, message_ids):
    async with _connect() as conn:
        await conn.execute(
            "UPDATE ads SET status='active', chat_id=?, thread_id=?, "
            "group_message_ids=?, published_at=?, updated_at=? WHERE id=?",
            (chat_id, thread_id, json.dumps(message_ids), now(), now(), ad_id),
        )
        await conn.commit()


async def get_ad(ad_id: int):
    async with _connect() as conn:
        cur = await conn.execute("SELECT * FROM ads WHERE id=?", (ad_id,))
        return await cur.fetchone()


async def get_ad_photos(ad_id: int):
    async with _connect() as conn:
        cur = await conn.execute(
            "SELECT file_id FROM ad_photos WHERE ad_id=? ORDER BY position", (ad_id,)
        )
        return [row["file_id"] for row in await cur.fetchall()]


async def delete_ad(ad_id: int):
    async with _connect() as conn:
        await conn.execute("DELETE FROM ad_photos WHERE ad_id=?", (ad_id,))
        await conn.execute("DELETE FROM ads WHERE id=?", (ad_id,))
        await conn.commit()


async def save_draft(user_id: int, step: str, data: dict):
    async with _connect() as conn:
        await conn.execute(
            "INSERT INTO drafts (user_id, step, data, updated_at) VALUES (?, ?, ?, ?) "
            "ON CONFLICT(user_id) DO UPDATE SET step=excluded.step, "
            "data=excluded.data, updated_at=excluded.updated_at",
            (user_id, step, json.dumps(data, ensure_ascii=False), now()),
        )
        await conn.commit()


async def get_draft(user_id: int):
    async with _connect() as conn:
        cur = await conn.execute(
            "SELECT step, data FROM drafts WHERE user_id=?", (user_id,)
        )
        row = await cur.fetchone()
        if not row:
            return None
        return {"step": row["step"], "data": json.loads(row["data"])}


async def delete_draft(user_id: int):
    async with _connect() as conn:
        await conn.execute("DELETE FROM drafts WHERE user_id=?", (user_id,))
        await conn.commit()


async def log_admin(admin_id: int, action: str, payload: str = ""):
    async with _connect() as conn:
        await conn.execute(
            "INSERT INTO admin_log (admin_id, action, payload, created_at) "
            "VALUES (?, ?, ?, ?)",
            (admin_id, action, payload, now()),
        )
        await conn.commit()
