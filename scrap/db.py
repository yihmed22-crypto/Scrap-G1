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
SCHEMA += """
CREATE TABLE IF NOT EXISTS roles(
  id INTEGER PRIMARY KEY,
  name_ar TEXT NOT NULL, name_en TEXT NOT NULL,
  permissions TEXT NOT NULL DEFAULT '[]',
  is_system INTEGER NOT NULL DEFAULT 0,
  created_at INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS audit_log(
  id INTEGER PRIMARY KEY,
  user_id INTEGER, username TEXT NOT NULL DEFAULT '',
  action TEXT NOT NULL, entity TEXT NOT NULL, entity_id TEXT NOT NULL DEFAULT '',
  label TEXT NOT NULL DEFAULT '',
  before TEXT, after TEXT,
  undone INTEGER NOT NULL DEFAULT 0,
  created_at INTEGER NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_audit_time ON audit_log(created_at);
CREATE TABLE IF NOT EXISTS settings_draft(
  key TEXT PRIMARY KEY,
  value_ar TEXT NOT NULL DEFAULT '',
  value_en TEXT NOT NULL DEFAULT ''
);
CREATE TABLE IF NOT EXISTS private_settings(
  key TEXT PRIMARY KEY,
  value TEXT NOT NULL DEFAULT ''
);
CREATE TABLE IF NOT EXISTS pages(
  id INTEGER PRIMARY KEY,
  slug TEXT NOT NULL UNIQUE,
  title_ar TEXT NOT NULL, title_en TEXT NOT NULL,
  body_ar TEXT NOT NULL DEFAULT '', body_en TEXT NOT NULL DEFAULT '',
  image TEXT NOT NULL DEFAULT '',
  video_url TEXT NOT NULL DEFAULT '',
  published INTEGER NOT NULL DEFAULT 1,
  in_menu INTEGER NOT NULL DEFAULT 0,
  sort_order INTEGER NOT NULL DEFAULT 0,
  created_at INTEGER NOT NULL, updated_at INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS buylist(
  id INTEGER PRIMARY KEY,
  name_ar TEXT NOT NULL, name_en TEXT NOT NULL,
  note_ar TEXT NOT NULL DEFAULT '', note_en TEXT NOT NULL DEFAULT '',
  price INTEGER NOT NULL DEFAULT 0,
  image TEXT NOT NULL DEFAULT '',
  active INTEGER NOT NULL DEFAULT 1,
  sort_order INTEGER NOT NULL DEFAULT 0,
  created_at INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS guarantees(
  id INTEGER PRIMARY KEY,
  buyer TEXT NOT NULL,
  item_ar TEXT NOT NULL DEFAULT '', item_en TEXT NOT NULL DEFAULT '',
  note_ar TEXT NOT NULL DEFAULT '', note_en TEXT NOT NULL DEFAULT '',
  video_url TEXT NOT NULL DEFAULT '',
  image TEXT NOT NULL DEFAULT '',
  active INTEGER NOT NULL DEFAULT 1,
  sort_order INTEGER NOT NULL DEFAULT 0,
  created_at INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS orders(
  id INTEGER PRIMARY KEY,
  product_id INTEGER,
  product_name_ar TEXT NOT NULL DEFAULT '', product_name_en TEXT NOT NULL DEFAULT '',
  price INTEGER NOT NULL DEFAULT 0,
  qty INTEGER NOT NULL DEFAULT 1,
  buyer TEXT NOT NULL, discord TEXT NOT NULL DEFAULT '', note TEXT NOT NULL DEFAULT '',
  status TEXT NOT NULL DEFAULT 'new',
  ticket_url TEXT NOT NULL DEFAULT '',
  admin_note TEXT NOT NULL DEFAULT '',
  lang TEXT NOT NULL DEFAULT 'ar',
  created_at INTEGER NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_orders_status ON orders(status, created_at);
CREATE TABLE IF NOT EXISTS selloffers(
  id INTEGER PRIMARY KEY,
  item TEXT NOT NULL, qty INTEGER NOT NULL DEFAULT 1, price INTEGER NOT NULL DEFAULT 0,
  seller TEXT NOT NULL, discord TEXT NOT NULL DEFAULT '', note TEXT NOT NULL DEFAULT '',
  status TEXT NOT NULL DEFAULT 'new',
  admin_note TEXT NOT NULL DEFAULT '',
  lang TEXT NOT NULL DEFAULT 'ar',
  created_at INTEGER NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_selloffers_status ON selloffers(status, created_at);
CREATE TABLE IF NOT EXISTS accounts(
  id INTEGER PRIMARY KEY,
  username TEXT NOT NULL UNIQUE COLLATE NOCASE,
  display TEXT NOT NULL DEFAULT '', discord TEXT NOT NULL DEFAULT '',
  password_hash TEXT NOT NULL,
  status TEXT NOT NULL DEFAULT 'active',
  failed_attempts INTEGER NOT NULL DEFAULT 0, locked_until INTEGER NOT NULL DEFAULT 0,
  login_count INTEGER NOT NULL DEFAULT 0, last_login INTEGER NOT NULL DEFAULT 0, last_seen INTEGER NOT NULL DEFAULT 0,
  last_ip TEXT NOT NULL DEFAULT '', admin_note TEXT NOT NULL DEFAULT '',
  created_at INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS account_sessions(
  token_hash TEXT PRIMARY KEY,
  account_id INTEGER NOT NULL REFERENCES accounts(id) ON DELETE CASCADE,
  csrf TEXT NOT NULL, expires_at INTEGER NOT NULL, created_at INTEGER NOT NULL,
  ip TEXT NOT NULL DEFAULT '', ua TEXT NOT NULL DEFAULT ''
);
CREATE INDEX IF NOT EXISTS idx_asess_acc ON account_sessions(account_id);
CREATE TABLE IF NOT EXISTS login_log(
  id INTEGER PRIMARY KEY, at INTEGER NOT NULL, kind TEXT NOT NULL, username TEXT NOT NULL DEFAULT '',
  ip TEXT NOT NULL DEFAULT '', ua TEXT NOT NULL DEFAULT '', ok INTEGER NOT NULL DEFAULT 0, reason TEXT NOT NULL DEFAULT ''
);
CREATE INDEX IF NOT EXISTS idx_login_log_user ON login_log(kind, username, id);
CREATE TABLE IF NOT EXISTS visits_daily(
  day TEXT PRIMARY KEY, views INTEGER NOT NULL DEFAULT 0, uniques INTEGER NOT NULL DEFAULT 0
);
CREATE TABLE IF NOT EXISTS visit_seen(
  day TEXT NOT NULL, h TEXT NOT NULL, PRIMARY KEY(day, h)
);
CREATE TABLE IF NOT EXISTS page_hits(
  day TEXT NOT NULL, path TEXT NOT NULL, views INTEGER NOT NULL DEFAULT 0, PRIMARY KEY(day, path)
);
"""


def _migrate(c):
    def cols(t):
        return {r["name"] for r in c.execute(f"PRAGMA table_info({t})").fetchall()}
    if "role_id" not in cols("users"):
        c.execute("ALTER TABLE users ADD COLUMN role_id INTEGER")
    for t in ("orders", "selloffers"):
        if "account_id" not in cols(t):
            c.execute(f"ALTER TABLE {t} ADD COLUMN account_id INTEGER")
        if "account_name" not in cols(t):
            c.execute(f"ALTER TABLE {t} ADD COLUMN account_name TEXT NOT NULL DEFAULT ''")
    if "publish_at" not in cols("news"):
        c.execute("ALTER TABLE news ADD COLUMN publish_at INTEGER NOT NULL DEFAULT 0")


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
    _migrate(conn())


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
