"""CMS layer: roles/permissions, audit log + undo, backup/restore, visit stats, orders, Discord webhook."""
import hashlib
import io
import json
import re
import threading
import time
import urllib.request
import zipfile
from datetime import datetime, timedelta, timezone

from . import accounts, config, db, media, resources, security
from .resources import ApiError

# ------------------------------------------------------------- permissions
PERMS = ("news", "pages", "members", "products", "orders", "applications", "media",
         "settings", "design", "discord", "publish", "audit", "backup", "users")
DEFAULT_ROLES = [
    ("مدير", "Manager", [p for p in PERMS if p not in ("users", "backup")]),
    ("محرر", "Editor", ["news", "pages", "media", "members"]),
    ("دعم ومبيعات", "Support", ["orders", "applications"]),
]


def ensure_roles():
    if db.scalar("SELECT COUNT(*) FROM roles"):
        return
    now = int(time.time())
    for ar, en, perms in DEFAULT_ROLES:
        db.execute("INSERT INTO roles(name_ar,name_en,permissions,is_system,created_at) VALUES(?,?,?,?,?)",
                   (ar, en, json.dumps(perms), 1, now))


def perms_for(session):
    if session["role"] == "owner":
        return list(PERMS)
    row = None
    rid = db.scalar("SELECT role_id FROM users WHERE id=?", (session["user_id"],))
    if rid:
        row = db.one("SELECT permissions FROM roles WHERE id=?", (rid,))
    if not row:
        row = db.one("SELECT permissions FROM roles WHERE name_en='Manager'")
    try:
        return [p for p in json.loads(row["permissions"]) if p in PERMS] if row else []
    except ValueError:
        return []


def need(req, *perms):
    """Raise 403 unless the session has at least one of the permissions."""
    have = set(req.session["perms"])
    if not have.intersection(perms):
        raise ApiError(403, "forbidden")


def clean_perms(value):
    if not isinstance(value, list) or any(p not in PERMS for p in value):
        raise ApiError(400, "invalid_field", field="permissions")
    return sorted(set(value), key=PERMS.index)


# -------------------------------------------------------------------- audit
def _dump(v):
    return None if v is None else json.dumps(v, ensure_ascii=False, default=str)


def log(session, action, entity, entity_id="", label="", before=None, after=None):
    return db.execute(
        "INSERT INTO audit_log(user_id,username,action,entity,entity_id,label,before,after,created_at) "
        "VALUES(?,?,?,?,?,?,?,?,?)",
        (session["user_id"] if session else None, session["username"] if session else "system", action, entity,
         str(entity_id), (label or "")[:200], _dump(before), _dump(after), int(time.time())))


def label_of(row):
    if not row:
        return ""
    for k in ("title_en", "name_en", "title_ar", "name_ar", "name", "gamertag", "buyer", "slug"):
        if row.get(k):
            return str(row[k])
    return ""


def audit_list(limit=100, offset=0, entity=""):
    where, args = "", []
    if entity:
        where, args = " WHERE entity=?", [entity]
    rows = db.query("SELECT id,user_id,username,action,entity,entity_id,label,undone,created_at FROM audit_log"
                    + where + " ORDER BY id DESC LIMIT ? OFFSET ?", (*args, limit, offset))
    for r in rows:
        r["undoable"] = (not r["undone"]) and r["action"] in ("create", "update", "delete", "publish") \
            and (r["entity"] in TABLE_OF or r["entity"] == "settings")
    return rows


TABLE_OF = {r.name: r.table for r in resources.ALL}
TABLE_OF["roles"] = "roles"


def _cols(table):
    return [r["name"] for r in db.query(f"PRAGMA table_info({table})")]


def undo(session, log_id):
    row = db.one("SELECT * FROM audit_log WHERE id=?", (log_id,))
    if not row:
        raise ApiError(404, "not_found")
    if row["undone"] or row["action"] not in ("create", "update", "delete", "publish"):
        raise ApiError(409, "not_undoable")
    before = json.loads(row["before"]) if row["before"] else None
    ent, action = row["entity"], row["action"]
    try:
        with db.tx():
            if ent == "settings":  # a publish: restore previous live values
                for key, old in (before or {}).items():
                    if old is None:
                        db.execute("DELETE FROM settings WHERE key=?", (key,))
                    else:
                        db.execute(
                            "INSERT INTO settings(key,value_ar,value_en) VALUES(?,?,?) ON CONFLICT(key) DO UPDATE "
                            "SET value_ar=excluded.value_ar, value_en=excluded.value_en",
                            (key, old["value_ar"], old["value_en"]))
            elif ent in TABLE_OF:
                table, eid = TABLE_OF[ent], int(row["entity_id"])
                cols = set(_cols(table))
                if action == "create":
                    db.execute(f"DELETE FROM {table} WHERE id=?", (eid,))
                elif action == "update":
                    if not db.scalar(f"SELECT 1 FROM {table} WHERE id=?", (eid,)):
                        raise ApiError(409, "not_undoable")
                    vals = {k: v for k, v in before.items() if k in cols and k != "id"}
                    sets = ", ".join(f"{k}=?" for k in vals)
                    db.execute(f"UPDATE {table} SET {sets} WHERE id=?", (*vals.values(), eid))
                else:  # delete -> re-insert the removed row
                    vals = {k: v for k, v in before.items() if k in cols}
                    db.execute(f"INSERT INTO {table}({', '.join(vals)}) VALUES({', '.join('?' for _ in vals)})",
                               tuple(vals.values()))
            else:
                raise ApiError(409, "not_undoable")
            db.execute("UPDATE audit_log SET undone=1 WHERE id=?", (log_id,))
    except ApiError:
        raise
    except Exception as e:
        raise ApiError(409, "conflict", str(e))
    log(session, "undo", ent, row["entity_id"], row["label"])


# ------------------------------------------------------------------- visits
def _norm_path(p):
    p = (p or "/")[:120]
    if not p.startswith("/") or any(c in p for c in "\r\n\x00 "):
        return None
    p = p.split("?")[0].split("#")[0].rstrip("/") or "/"
    return p if re.fullmatch(r"/[A-Za-z0-9_./-]*", p) else None


def record_hit(ip, ua, path):
    path = _norm_path(path)
    if not path or path.startswith(("/admin", "/api")):
        return
    day = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    h = security.ip_hash(f"{ip}|{ua}|{day}")
    with db.tx():
        new = db.execute("INSERT OR IGNORE INTO visit_seen(day,h) VALUES(?,?)", (day, h))
        fresh = db.scalar("SELECT changes()")
        db.execute("INSERT INTO visits_daily(day,views,uniques) VALUES(?,1,?) ON CONFLICT(day) DO UPDATE "
                   "SET views=views+1, uniques=uniques+?", (day, fresh, fresh))
        if db.scalar("SELECT COUNT(*) FROM page_hits WHERE day=?", (day,)) < 400 or \
                db.scalar("SELECT 1 FROM page_hits WHERE day=? AND path=?", (day, path)):
            db.execute("INSERT INTO page_hits(day,path,views) VALUES(?,?,1) ON CONFLICT(day,path) DO UPDATE "
                       "SET views=views+1", (day, path))
        cutoff = (datetime.now(timezone.utc) - timedelta(days=60)).strftime("%Y-%m-%d")
        db.execute("DELETE FROM visit_seen WHERE day<?", (cutoff,))


def full_stats():
    c = db.scalar
    today = datetime.now(timezone.utc).date()
    days = [(today - timedelta(days=i)).strftime("%Y-%m-%d") for i in range(13, -1, -1)]
    per = {r["day"]: r for r in db.query("SELECT * FROM visits_daily WHERE day>=?", (days[0],))}
    series = [{"day": d, "views": per.get(d, {}).get("views", 0), "uniques": per.get(d, {}).get("uniques", 0)}
              for d in days]
    week = days[-7]
    top_pages = db.query("SELECT path, SUM(views) AS views FROM page_hits WHERE day>=? GROUP BY path "
                         "ORDER BY views DESC LIMIT 8", (week,))
    by_status = {r["status"]: r["n"] for r in db.query("SELECT status, COUNT(*) AS n FROM orders GROUP BY status")}
    top_products = db.query(
        "SELECT product_name_ar, product_name_en, SUM(qty) AS qty, COUNT(*) AS orders FROM orders "
        "WHERE status<>'cancelled' GROUP BY product_id, product_name_en ORDER BY qty DESC LIMIT 5")
    return {
        "news": c("SELECT COUNT(*) FROM news"), "members": c("SELECT COUNT(*) FROM members"),
        "products": c("SELECT COUNT(*) FROM products"), "products_active": c("SELECT COUNT(*) FROM products WHERE active=1"),
        "categories": c("SELECT COUNT(*) FROM categories"), "pages": c("SELECT COUNT(*) FROM pages"),
        "applications_new": c("SELECT COUNT(*) FROM applications WHERE status='new'"),
        "applications": c("SELECT COUNT(*) FROM applications"),
        "orders": c("SELECT COUNT(*) FROM orders"), "orders_new": by_status.get("new", 0),
        "selloffers_new": c("SELECT COUNT(*) FROM selloffers WHERE status='new'"),
        **accounts.counts(),
        "orders_by_status": by_status,
        "revenue_done": c("SELECT COALESCE(SUM(price*qty),0) FROM orders WHERE status='done'"),
        "media": c("SELECT COUNT(*) FROM media"), "admins": c("SELECT COUNT(*) FROM users"),
        "visits_today": per.get(days[-1], {}).get("views", 0), "uniques_today": per.get(days[-1], {}).get("uniques", 0),
        "visits_7d": sum(x["views"] for x in series[-7:]), "uniques_7d": sum(x["uniques"] for x in series[-7:]),
        "visits_total": c("SELECT COALESCE(SUM(views),0) FROM visits_daily"),
        "uniques_total": c("SELECT COALESCE(SUM(uniques),0) FROM visits_daily"),
        "series": series, "top_pages": top_pages, "top_products": top_products,
        "pending_changes": len(resources.pending_keys()),
        "latest_applications": db.query(
            "SELECT id,gamertag,discord,status,created_at FROM applications ORDER BY created_at DESC LIMIT 5"),
        "latest_orders": db.query(
            "SELECT id,buyer,product_name_ar,product_name_en,qty,status,created_at FROM orders "
            "ORDER BY created_at DESC LIMIT 5"),
        "activity": audit_list(8),
    }


# ------------------------------------------------------------------- orders
def login_required():
    return resources.get_settings().get("login_required", {"en": "1"}).get("en", "1") != "0"


def _need_account(acct):
    if acct is None and login_required():
        raise ApiError(401, "login_required")


def create_order(ip, data, acct=None):
    _need_account(acct)
    if not resources.get_settings().get("orders_enabled", {"en": "1"}).get("en", "1") in ("1", ""):
        raise ApiError(403, "orders_disabled")
    f = resources.F
    buyer = f("text", True, 60).clean("buyer", data.get("buyer"))
    if len(buyer) < 2:
        raise ApiError(400, "required_field", field="buyer")
    discord = f("text", False, 60).clean("discord", data.get("discord"))
    note = f("long", False, 500).clean("note", data.get("note"))
    qty = f("int", False, lo=1, hi=99, default=1).clean("qty", data.get("qty") or 1)
    if qty < 1:
        raise ApiError(400, "out_of_range", field="qty")
    prod = db.one("SELECT id,name_ar,name_en,price FROM products WHERE slug=? AND active=1",
                  (str(data.get("product", ""))[:60],))
    if not prod:
        raise ApiError(404, "not_found")
    if not security.limiter.hit("order:" + ip, 6, 3600):
        raise ApiError(429, "too_many_requests")
    lang = data.get("lang") if data.get("lang") in config.LANGS else config.DEFAULT_LANG
    oid = db.execute(
        "INSERT INTO orders(product_id,product_name_ar,product_name_en,price,qty,buyer,discord,note,lang,created_at,account_id,account_name) "
        "VALUES(?,?,?,?,?,?,?,?,?,?,?,?)",
        (prod["id"], prod["name_ar"], prod["name_en"], prod["price"], qty, buyer, discord, note, lang, int(time.time()),
         acct["account_id"] if acct else None, acct["username"] if acct else ""))
    order = db.one("SELECT * FROM orders WHERE id=?", (oid,))
    notify_discord(order)
    return order


def create_sell_offer(ip, data, acct=None):
    _need_account(acct)
    f = resources.F
    seller = f("text", True, 60).clean("seller", data.get("seller"))
    if len(seller) < 2:
        raise ApiError(400, "required_field", field="seller")
    item = f("text", True, 100).clean("item", data.get("item"))
    if len(item) < 2:
        raise ApiError(400, "required_field", field="item")
    discord = f("text", False, 60).clean("discord", data.get("discord"))
    note = f("long", False, 500).clean("note", data.get("note"))
    qty = f("int", False, lo=1, hi=9999, default=1).clean("qty", data.get("qty") or 1)
    price = f("int", False, lo=0, hi=100_000_000, default=0).clean("price", data.get("price") or 0)
    if not security.limiter.hit("selloffer:" + ip, 6, 3600):
        raise ApiError(429, "too_many_requests")
    lang = data.get("lang") if data.get("lang") in config.LANGS else config.DEFAULT_LANG
    oid = db.execute(
        "INSERT INTO selloffers(item,qty,price,seller,discord,note,lang,created_at,account_id,account_name) VALUES(?,?,?,?,?,?,?,?,?,?)",
        (item, qty, price, seller, discord, note, lang, int(time.time()),
         acct["account_id"] if acct else None, acct["username"] if acct else ""))
    offer = db.one("SELECT * FROM selloffers WHERE id=?", (oid,))
    notify_sell_offer(offer)
    return offer


# ------------------------------------------------------------------ discord
PRIVATE_KEYS = {
    "discord_webhook": resources.F("text", max=300),
    "discord_mention": resources.F("text", max=40),
    "discord_ticket_channel": resources.F("text", max=60),
    "discord_template_ar": resources.F("long", max=800),
    "discord_template_en": resources.F("long", max=800),
    "discord_notify_orders": resources.F("bool", default=1),
    "discord_notify_applications": resources.F("bool"),
    "discord_public_key": resources.F("text", max=64),
}
WEBHOOK_RE = re.compile(r"^https://(discord|discordapp)\.com/api/webhooks/\d+/[A-Za-z0-9_\-]+$")
DEFAULT_TEMPLATE = {
    "ar": "🛒 **طلب جديد #{order_id}**\nالمنتج: {product} × {qty}\nالإجمالي: {total} {currency}\nالمشتري: {buyer}\nديسكورد: {discord}\n{note}",
    "en": "🛒 **New order #{order_id}**\nItem: {product} × {qty}\nTotal: {total} {currency}\nBuyer: {buyer}\nDiscord: {discord}\n{note}",
}


def private_get(key, default=""):
    v = db.scalar("SELECT value FROM private_settings WHERE key=?", (key,))
    return default if v is None else v


def private_all():
    out = {k: private_get(k) for k in PRIVATE_KEYS}
    hook = out.pop("discord_webhook")
    out["webhook_set"] = bool(hook)
    out["webhook_hint"] = ("…" + hook[-6:]) if hook else ""
    out["last_status"] = private_get("discord_last_status")
    out["templates_default"] = DEFAULT_TEMPLATE
    return out


def private_save(data):
    if not isinstance(data, dict):
        raise ApiError(400, "invalid_body")
    cleaned = {}
    for k, v in data.items():
        if k == "clear_webhook":
            if v:
                cleaned["discord_webhook"] = ""
            continue
        if k not in PRIVATE_KEYS:
            raise ApiError(400, "invalid_field", field=k)
        if k == "discord_webhook":
            if not v:  # empty = keep the stored one
                continue
            v = PRIVATE_KEYS[k].clean(k, v)
            if not WEBHOOK_RE.match(v) and not (_ANY_HOST and v.startswith("http://127.0.0.1")):
                raise ApiError(400, "invalid_url", field=k)
            cleaned[k] = v
            continue
        if k == "discord_mention":
            v = PRIVATE_KEYS[k].clean(k, v)
            if v and not re.fullmatch(r"\d{5,25}", v):
                raise ApiError(400, "invalid_field", field=k)
            cleaned[k] = v
            continue
        if k == "discord_public_key":
            v = PRIVATE_KEYS[k].clean(k, v).strip()
            if v and not re.fullmatch(r"[0-9a-fA-F]{64}", v):
                raise ApiError(400, "invalid_field", field=k)
            cleaned[k] = v.lower()
            continue
        cleaned[k] = str(PRIVATE_KEYS[k].clean(k, v))
    with db.tx():
        for k, v in cleaned.items():
            db.execute("INSERT INTO private_settings(key,value) VALUES(?,?) ON CONFLICT(key) DO UPDATE SET value=excluded.value",
                       (k, v))


import os
_ANY_HOST = os.environ.get("SCRAP_WEBHOOK_ALLOW_LOCAL") == "1"  # used only by the automated tests


DEFAULT_CURRENCY = {"ar": "عملة SCRAP", "en": "SCRAP Coins"}


def currency(lang="ar"):
    """Currency label shown next to prices (editable in the admin settings)."""
    lang = lang if lang in DEFAULT_CURRENCY else "ar"
    v = (resources.get_settings().get("currency") or {}).get(lang, "").strip()
    return "" if v == "-" else (v or DEFAULT_CURRENCY[lang])   # "-" = show no currency name


def render_message(order):
    lang = order.get("lang") or "ar"
    tpl = private_get("discord_template_" + lang) or DEFAULT_TEMPLATE[lang]
    chan = private_get("discord_ticket_channel")
    vals = {"order_id": order["id"], "product": order["product_name_" + lang] or order["product_name_en"],
            "qty": order["qty"], "total": order["price"] * order["qty"], "buyer": order["buyer"],
            "discord": order["discord"] or "—", "note": order["note"] or "", "currency": currency(lang)}

    class D(dict):
        def __missing__(self, k):
            return "{" + k + "}"
    text = tpl.format_map(D(vals))
    if chan:
        text += ("\n🎫 افتح تذكرة في: #" if lang == "ar" else "\n🎫 Open a ticket in: #") + chan
    mention = private_get("discord_mention")
    return ((f"<@&{mention}> " if mention else "") + text)[:1900]


def post_webhook(content, mention=""):
    hook = private_get("discord_webhook")
    if not hook:
        return "no_webhook"
    payload = {"content": content, "allowed_mentions": {"parse": [], "roles": [mention] if mention else []}}
    req = urllib.request.Request(hook, json.dumps(payload).encode(), {
        "Content-Type": "application/json", "User-Agent": "SCRAP-CMS/1.0"})
    try:
        with urllib.request.urlopen(req, timeout=8) as r:
            return "ok" if r.status < 300 else f"http_{r.status}"
    except Exception as e:  # network blocked, bad webhook, ...
        return "error: " + str(e)[:120]


def _send_and_record(content, mention):
    status = post_webhook(content, mention)
    db.execute("INSERT INTO private_settings(key,value) VALUES('discord_last_status',?) ON CONFLICT(key) DO UPDATE "
               "SET value=excluded.value", (f"{status} @ {int(time.time())}",))


def notify_discord(order, wait=False):
    if not private_get("discord_webhook") or private_get("discord_notify_orders", "1") != "1":
        return
    content, mention = render_message(order), private_get("discord_mention")
    if wait:
        _send_and_record(content, mention)
    else:
        threading.Thread(target=_send_and_record, args=(content, mention), daemon=True).start()


def notify_sell_offer(o):
    if not private_get("discord_webhook") or private_get("discord_notify_orders", "1") != "1":
        return
    cur = currency("ar")
    text = (f"💰 **عرض بيع جديد #{o['id']}**\nالمادة: {o['item']} × {o['qty']}\n"
            f"السعر اللي بده ياه: {o['price']} {cur}\nالبايع: {o['seller']}\nديسكورد: {o['discord'] or '—'}\n{o['note']}").rstrip()
    mention = private_get("discord_mention")
    text = ((f"<@&{mention}> " if mention else "") + text)[:1900]
    threading.Thread(target=_send_and_record, args=(text, mention), daemon=True).start()


def notify_application(app):
    if not private_get("discord_webhook") or private_get("discord_notify_applications") != "1":
        return
    text = f"📥 طلب انضمام جديد / New join application\n{app['gamertag']} — {app['discord'] or '—'}"
    threading.Thread(target=_send_and_record, args=(text, ""), daemon=True).start()


# ------------------------------------------------------------ backup/restore
SECRET_KEYS = ("discord_webhook", "turnstile_secret")
BACKUP_TABLES = ["roles", "settings", "categories", "products", "buylist", "guarantees", "news", "members", "pages", "applications",
                 "accounts", "orders", "selloffers", "media", "visits_daily", "page_hits", "private_settings"]
MAX_RESTORE = 60 * 1024 * 1024
SAFE_FILE = re.compile(r"^[A-Za-z0-9_.-]{1,120}$")


def make_backup():
    tables = {}
    for t in BACKUP_TABLES:
        rows = db.query(f"SELECT * FROM {t}")
        if t == "private_settings":
            rows = [r for r in rows if r["key"] not in SECRET_KEYS]  # never put secrets in a file
        tables[t] = rows
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("data.json", json.dumps({"app": "scrap", "version": 1, "created_at": int(time.time()),
                                            "tables": tables}, ensure_ascii=False))
        for m in tables["media"]:
            f = config.UPLOAD_DIR / m["filename"]
            if SAFE_FILE.match(m["filename"]) and f.is_file():
                z.write(f, "uploads/" + m["filename"])
    return buf.getvalue()


def restore_backup(raw, session):
    try:
        z = zipfile.ZipFile(io.BytesIO(raw))
        info = z.getinfo("data.json")
        if info.file_size > 40 * 1024 * 1024:
            raise ApiError(400, "invalid_backup")
        doc = json.loads(z.read("data.json").decode("utf-8"))
    except ApiError:
        raise
    except Exception:
        raise ApiError(400, "invalid_backup")
    if doc.get("app") != "scrap" or not isinstance(doc.get("tables"), dict):
        raise ApiError(400, "invalid_backup")
    tables = doc["tables"]
    for t, rows in tables.items():
        if t not in BACKUP_TABLES or not isinstance(rows, list) or any(not isinstance(r, dict) for r in rows):
            raise ApiError(400, "invalid_backup")
    # safety copy of the current state before touching anything
    bdir = config.DATA_DIR / "backups"
    bdir.mkdir(parents=True, exist_ok=True)
    (bdir / f"pre-restore-{int(time.time())}.zip").write_bytes(make_backup())
    for old in sorted(bdir.glob("pre-restore-*.zip"))[:-5]:
        old.unlink(missing_ok=True)
    order = ["private_settings", "page_hits", "visits_daily", "media", "selloffers", "orders", "accounts", "applications", "pages", "members",
             "news", "products", "guarantees", "buylist", "categories", "settings", "roles"]
    c = db.conn()
    try:
        with db.tx():
            c.execute("PRAGMA defer_foreign_keys=ON")
            for t in order:
                if t in tables:
                    keep = "WHERE key IN ('discord_webhook','turnstile_secret')" if t == "private_settings" else ""
                    c.execute(f"DELETE FROM {t} {keep}")
            for t in reversed(order):
                if t not in tables:
                    continue
                cols = set(_cols(t))
                for row in tables[t]:
                    vals = {k: v for k, v in row.items() if k in cols}
                    if t == "private_settings" and vals.get("key") in SECRET_KEYS:
                        continue
                    if not vals:
                        continue
                    c.execute(f"INSERT OR REPLACE INTO {t}({', '.join(vals)}) VALUES({', '.join('?' for _ in vals)})",
                              tuple(vals.values()))
            c.execute("DELETE FROM settings_draft")
            c.execute("UPDATE users SET role_id=NULL WHERE role_id IS NOT NULL AND role_id NOT IN (SELECT id FROM roles)")
    except ApiError:
        raise
    except Exception as e:
        raise ApiError(400, "invalid_backup", str(e)[:200])
    restored_files = 0
    config.UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    for name in z.namelist():
        if not name.startswith("uploads/"):
            continue
        fn = name[len("uploads/"):]
        if not SAFE_FILE.match(fn) or z.getinfo(name).file_size > config.MAX_UPLOAD_BYTES:
            continue
        data = z.read(name)
        if media.sniff(data):
            (config.UPLOAD_DIR / fn).write_bytes(data)
            restored_files += 1
    log(session, "restore", "backup", "", f"{sum(len(v) for v in tables.values())} rows")
    return {"ok": True, "rows": sum(len(v) for v in tables.values()), "files": restored_files}
