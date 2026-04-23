# =============================================================
# database.py  ─  DB接続・初期化
# =============================================================

import sqlite3
from flask import g
from config import DATABASE


# ── 接続取得（リクエストスコープ） ───────────────────────────
def get_db():
    db = getattr(g, '_database', None)
    if db is None:
        db = g._database = sqlite3.connect(DATABASE)
        db.row_factory = sqlite3.Row
        db.execute('PRAGMA journal_mode=WAL')
        db.execute('PRAGMA foreign_keys=ON')
    return db


def close_db(exception=None):
    db = getattr(g, '_database', None)
    if db is not None:
        db.close()


# ── テーブル初期化 ────────────────────────────────────────────
_DDL = """
CREATE TABLE IF NOT EXISTS opinions (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    unified_id  TEXT    NOT NULL,
    age_group   TEXT    NOT NULL,
    category    TEXT    NOT NULL DEFAULT '',
    content     TEXT    NOT NULL,
    agree_count INTEGER NOT NULL DEFAULT 0,
    created_at  DATETIME DEFAULT (datetime('now','localtime')),
    updated_at  DATETIME DEFAULT (datetime('now','localtime'))
);

CREATE TABLE IF NOT EXISTS opinion_history (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    opinion_id  INTEGER NOT NULL,
    unified_id  TEXT    NOT NULL,
    category    TEXT    NOT NULL DEFAULT '',
    content     TEXT    NOT NULL,
    agree_count INTEGER NOT NULL,
    action      TEXT    NOT NULL,
    recorded_at DATETIME DEFAULT (datetime('now','localtime'))
);

CREATE TABLE IF NOT EXISTS agrees (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    opinion_id  INTEGER NOT NULL,
    unified_id  TEXT    NOT NULL,
    created_at  DATETIME DEFAULT (datetime('now','localtime')),
    UNIQUE(opinion_id, unified_id)
);

CREATE TABLE IF NOT EXISTS user_post_count (
    unified_id  TEXT PRIMARY KEY,
    post_count  INTEGER NOT NULL DEFAULT 0
);
"""

_MIGRATIONS = [
    "ALTER TABLE opinions        ADD COLUMN category TEXT NOT NULL DEFAULT ''",
    "ALTER TABLE opinion_history ADD COLUMN category TEXT NOT NULL DEFAULT ''",
]


def init_db():
    """テーブル作成 + マイグレーション（既存DB互換）。"""
    db = sqlite3.connect(DATABASE)
    db.execute('PRAGMA foreign_keys=ON')
    db.executescript(_DDL)
    for sql in _MIGRATIONS:
        try:
            db.execute(sql)
        except Exception:
            pass  # カラム追加済みの場合は無視
    db.commit()
    db.close()
