"""SQLite access layer: schema, thread-local connections, tiny helpers."""
import sqlite3
import threading
from contextlib import contextmanager

from . import config

_local = threading.local()

SCHEMA = """
CREATE TABLE IF NOT EXISTS users(
  id INTEGER PRIMARY KEY,
  username TEXT NOT NULL UNIQUE COLLATE NOCASE,
  password_hash TEXT NOT NULL,
  role TEXT NOT NULL DEFAULT 'admin',
  must_change INTEGER NOT NULL DEFAULT 0,
  failed_attempts INTEGER NOT NULL DEFAULT 0,
  locked_until INTEGER NOT NULL DEFAULT 0,
  created_at INTEGER NOT NULL,
  last_login INTEGER
);
CREATE TABLE IF NOT EXISTS sessions(
  token_hash TEXT PRIMARY KEY,
  user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  csrf TEXT NOT NULL,
  expires_at INTEGER NOT NULL,
  created_at INTEGER NOT NULL,
  ip TEXT, ua TEXT
);
CREATE TABLE IF NOT EXISTS settings(
  key TEXT PRIMARY KEY,
  value_ar TEXT NOT NULL DEFAULT '',
  value_en TEXT NOT NULL DEFAULT ''
);
CREATE TABLE IF NOT EXISTS news(
  id INTEGER PRIMARY KEY,
  title_ar TEXT NOT NULL, title_en TEXT NOT NULL,
  summary_ar TEXT NOT NULL DEFAULT '', summary_en TEXT NOT NULL DEFAULT '',
  body_ar TEXT NOT NULL DEFAULT '', body_en TEXT NOT NULL DEFAULT '',
  image TEXT NOT NULL DEFAULT '',
  pinned INTEGER NOT NULL DEFAULT 0,
  published INTEGER NOT NULL DEFAULT 1,
  created_at INTEGER NOT NULL, updated_at INTEGER NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_news_pub ON news(published, pinned, created_at);
CREATE TABLE IF NOT EXISTS members(
  id INTEGER PRIMARY KEY,
  name TEXT NOT NULL,
  role_ar TEXT NOT NULL DEFAULT '', role_en TEXT NOT NULL DEFAULT '',
  bio_ar TEXT NOT NULL DEFAULT '', bio_en TEXT NOT NULL DEFAULT '',
  image TEXT NOT NULL DEFAULT '',
  social_url TEXT NOT NULL DEFAULT '',
  sort_order INTEGER NOT NULL DEFAULT 0,
  active INTEGER NOT NULL DEFAULT 1,
  created_at INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS categories(
  id INTEGER PRIMARY KEY,
  slug TEXT NOT NULL UNIQUE,
  name_ar TEXT NOT NULL, name_en TEXT NOT NULL,
  icon TEXT NOT NULL DEFAULT 'blade',
  sort_order INTEGER NOT NULL DEFAULT 0
);
CREATE TABLE IF NOT EXISTS products(
  id INTEGER PRIMARY KEY,
  slug TEXT NOT NULL UNIQUE,
  category_id INTEGER NOT NULL REFERENCES categories(id) ON DELETE RESTRICT,
  name_ar TEXT NOT NULL, name_en TEXT NOT NULL,
  desc_ar TEXT NOT NULL DEFAULT '', desc_en TEXT NOT NULL DEFAULT '',
  price INTEGER NOT NULL DEFAULT 0,
  rarity TEXT NOT NULL DEFAULT 'common',
  image TEXT NOT NULL DEFAULT '',
  stat_power INTEGER NOT NULL DEFAULT 50,
  stat_speed INTEGER NOT NULL DEFAULT 50,
  stat_range INTEGER NOT NULL DEFAULT 50,
  stat_control INTEGER NOT NULL DEFAULT 50,
  featured INTEGER NOT NULL DEFAULT 0,
  active INTEGER NOT NULL DEFAULT 1,
  created_at INTEGER NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_products_cat ON products(category_id, active);
CREATE TABLE IF NOT EXISTS applications(
  id INTEGER PRIMARY KEY,
  gamertag TEXT NOT NULL,
  discord TEXT NOT NULL DEFAULT '',
  message TEXT NOT NULL DEFAULT '',
  lang TEXT NOT NULL DEFAULT 'ar',
  status TEXT NOT NULL DEFAULT 'new',
  ip_hash TEXT NOT NULL DEFAULT '',
  created_at INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS media(
  id INTEGER PRIMARY KEY,
  filename TEXT NOT NULL UNIQUE,
  original TEXT NOT NULL DEFAULT '',
  mime TEXT NOT NULL,
  size INTEGER NOT NULL,
  created_at INTEGER NOT NULL
);
"""


def conn() -> sqlite3.Connection:
    c = getattr(_local, "conn", None)
    if c is None:
        config.DATA_DIR.mkdir(parents=True, exist_ok=True)
        c = sqlite3.connect(str(config.DB_PATH), timeout=15, isolation_level=None)
        c.row_factory = sqlite3.Row
        c.execute("PRAGMA journal_mode=WAL")
        c.execute("PRAGMA synchronous=NORMAL")
        c.execute("PRAGMA foreign_keys=ON")
        _local.conn = c
    return c


def init():
    conn().executescript(SCHEMA)


def query(sql, args=()):
    return [dict(r) for r in conn().execute(sql, args).fetchall()]


def one(sql, args=()):
    r = conn().execute(sql, args).fetchone()
    return dict(r) if r else None


def scalar(sql, args=()):
    r = conn().execute(sql, args).fetchone()
    return r[0] if r else None


def execute(sql, args=()):
    return conn().execute(sql, args).lastrowid


@contextmanager
def tx():
    c = conn()
    c.execute("BEGIN IMMEDIATE")
    try:
        yield c
        c.execute("COMMIT")
    except BaseException:
        c.execute("ROLLBACK")
        raise
