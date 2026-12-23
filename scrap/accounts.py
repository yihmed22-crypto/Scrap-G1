"""Visitor accounts: registration, login, sessions, lockout, security log, admin helpers."""
import hashlib
import os
import re
import secrets
import time

from . import config, db, security
from .resources import ApiError, F

ACCOUNT_COOKIE = "scrap_acct"
SESSION_DAYS = 14
MAX_SESSIONS = 5
ONLINE_WINDOW = 300            # seconds: "online now" = seen in the last 5 minutes
STATUSES = ("active", "disabled", "banned")
USERNAME_RE = re.compile(r"^[A-Za-z0-9_]{3,24}$")
COMMON = {"password", "12345678", "123456789", "1234567890", "qwerty123", "iloveyou1", "password1",
          "11111111", "00000000", "abc12345", "scrap1234", "scrap12345"}


def _th(token):
    return hashlib.sha256(token.encode()).hexdigest()


def password_problem(pw, username=""):
    if not isinstance(pw, str) or len(pw) < 8 or len(pw) > 200:
        return "weak_account_password"
    if not re.search(r"[A-Za-z\u0600-\u06FF]", pw) or not re.search(r"\d", pw):
        return "weak_account_password"
    low = pw.lower()
    if low in COMMON or (username and (low == username.lower() or username.lower() in low and len(username) >= len(pw) - 2)):
        return "weak_account_password"
    return None


# ------------------------------------------------- Cloudflare Turnstile (free CAPTCHA)
TS_URL = os.environ.get("SCRAP_TURNSTILE_URL", "https://challenges.cloudflare.com/turnstile/v0/siteverify")
TS_SITEKEY_RE = re.compile(r"^[0-9A-Za-z_-]{8,80}$")


def _pget(key):
    return db.scalar("SELECT value FROM private_settings WHERE key=?", (key,)) or ""


def _pset(key, value):
    if value:
        db.execute("INSERT INTO private_settings(key,value) VALUES(?,?) ON CONFLICT(key) DO UPDATE SET value=excluded.value", (key, value))
    else:
        db.execute("DELETE FROM private_settings WHERE key=?", (key,))


def ts_site_key():
    return _pget("turnstile_site_key") if _pget("turnstile_secret") else ""


def ts_config():
    return {"site_key": _pget("turnstile_site_key"), "has_secret": bool(_pget("turnstile_secret")), "enabled": bool(ts_site_key()),
            "last": _pget("turnstile_last")}


def ts_save(data):
    if data.get("clear"):
        _pset("turnstile_site_key", ""); _pset("turnstile_secret", ""); return
    site = str(data.get("site_key", "")).strip()
    if site and not TS_SITEKEY_RE.match(site):
        raise ApiError(400, "invalid_field", field="site_key")
    secret = str(data.get("secret", "")).strip()
    if secret and not TS_SITEKEY_RE.match(secret):
        raise ApiError(400, "invalid_field", field="secret")
    _pset("turnstile_site_key", site)
    if secret:
        _pset("turnstile_secret", secret)


def _ts_call(response, ip, secret=None):
    import json, urllib.parse, urllib.request
    body = urllib.parse.urlencode({"secret": secret or _pget("turnstile_secret"), "response": response, "remoteip": ip}).encode()
    req = urllib.request.Request(TS_URL, body, {"Content-Type": "application/x-www-form-urlencoded", "User-Agent": "SCRAP-CMS/1.0"})
    with urllib.request.urlopen(req, timeout=6) as r:
        return json.loads(r.read(20000).decode())


def ts_test():
    """Reachability + secret check: a dummy token must come back as 'invalid-input-response' when the secret is right."""
    if not _pget("turnstile_secret"):
        raise ApiError(400, "turnstile_not_configured")
    try:
        r = _ts_call("test-token", "127.0.0.1")
    except Exception as e:
        _pset("turnstile_last", f"unreachable @ {int(time.time())}")
        return {"reachable": False, "secret_ok": None, "error": str(e)[:120]}
    codes = r.get("error-codes") or []
    ok = "invalid-input-secret" not in codes and "missing-input-secret" not in codes
    _pset("turnstile_last", f"{'ok' if ok else 'bad_secret'} @ {int(time.time())}")
    return {"reachable": True, "secret_ok": ok, "codes": codes}


def ts_gate(ip, ua, data, username):
    """Verify the CAPTCHA token when Turnstile is enabled. If Cloudflare cannot be reached we let the request through
    (so a network problem never locks everybody out) but record it in the security log."""
    if not ts_site_key():
        return
    token = str(data.get("cf_token", ""))[:2100]
    if not token:
        log_event("account", username, ip, ua, False, "captcha_missing")
        raise ApiError(400, "captcha_required")
    try:
        ok = bool(_ts_call(token, ip).get("success"))
    except Exception:
        log_event("account", username, ip, ua, True, "captcha_unreachable")
        return
    if not ok:
        log_event("account", username, ip, ua, False, "captcha_failed")
        raise ApiError(403, "captcha_failed")


# --------------------------------------------------------------- security log
def log_event(kind, username, ip, ua, ok, reason=""):
    db.execute("INSERT INTO login_log(at,kind,username,ip,ua,ok,reason) VALUES(?,?,?,?,?,?,?)",
               (int(time.time()), kind, (username or "")[:64], (ip or "")[:64], (ua or "")[:200], 1 if ok else 0, reason[:60]))
    if secrets.randbelow(50) == 0:                       # keep the log bounded
        db.execute("DELETE FROM login_log WHERE id NOT IN (SELECT id FROM login_log ORDER BY id DESC LIMIT 3000)")


# ------------------------------------------------------------------- sessions
def _create_session(account_id, ip, ua):
    token, csrf = secrets.token_urlsafe(32), secrets.token_urlsafe(24)
    now = int(time.time())
    db.execute("INSERT INTO account_sessions(token_hash,account_id,csrf,expires_at,created_at,ip,ua) VALUES(?,?,?,?,?,?,?)",
               (_th(token), account_id, csrf, now + SESSION_DAYS * 86400, now, ip[:64], (ua or "")[:200]))
    db.execute("DELETE FROM account_sessions WHERE expires_at<=?", (now,))
    db.execute("DELETE FROM account_sessions WHERE account_id=? AND token_hash NOT IN "
               "(SELECT token_hash FROM account_sessions WHERE account_id=? ORDER BY created_at DESC LIMIT ?)",
               (account_id, account_id, MAX_SESSIONS))
    return token, csrf


def get_session(token):
    """Return the session joined with its account, only for active accounts."""
    if not token:
        return None
    now = int(time.time())
    s = db.one("SELECT s.token_hash, s.csrf, a.id AS account_id, a.username, a.display, a.discord, a.status, a.last_seen "
               "FROM account_sessions s JOIN accounts a ON a.id=s.account_id WHERE s.token_hash=? AND s.expires_at>?",
               (_th(token), now))
    if not s or s["status"] != "active":
        return None
    if now - s["last_seen"] > 60:
        db.execute("UPDATE accounts SET last_seen=? WHERE id=?", (now, s["account_id"]))
    return s


def destroy_session(token):
    db.execute("DELETE FROM account_sessions WHERE token_hash=?", (_th(token),))


def destroy_account_sessions(account_id, except_hash=None):
    if except_hash:
        db.execute("DELETE FROM account_sessions WHERE account_id=? AND token_hash<>?", (account_id, except_hash))
    else:
        db.execute("DELETE FROM account_sessions WHERE account_id=?", (account_id,))


def public(s):
    return {"username": s["username"], "display": s["display"] or s["username"], "discord": s["discord"], "csrf": s["csrf"]}


# ------------------------------------------------------------- register/login
def register(ip, ua, data):
    f = F
    username = str(data.get("username", "")).strip()
    if not USERNAME_RE.match(username):
        raise ApiError(400, "invalid_username")
    display = f("text", False, 40).clean("display", data.get("display")) or username
    discord = f("text", False, 60).clean("discord", data.get("discord"))
    pw = str(data.get("password", ""))
    if password_problem(pw, username):
        raise ApiError(400, "weak_account_password")
    if not security.limiter.hit("reg-ip:" + ip, 5, 3600):
        raise ApiError(429, "too_many_requests")
    ts_gate(ip, ua, data, username)
    if db.one("SELECT 1 AS x FROM accounts WHERE username=?", (username,)):
        raise ApiError(409, "username_taken")
    now = int(time.time())
    try:
        aid = db.execute("INSERT INTO accounts(username,display,discord,password_hash,last_login,last_seen,last_ip,login_count,created_at) "
                         "VALUES(?,?,?,?,?,?,?,1,?)",
                         (username, display, discord, security.hash_password(pw), now, now, ip[:64], now))
    except Exception:
        raise ApiError(409, "username_taken")
    log_event("account", username, ip, ua, True, "register")
    token, csrf = _create_session(aid, ip, ua)
    return token, {"username": username, "display": display, "discord": discord, "csrf": csrf}


def login(ip, ua, data):
    username = str(data.get("username", "")).strip()[:64]
    password = str(data.get("password", ""))[:200]
    lim = security.limiter
    if not lim.hit("alogin-ip:" + ip, 30, 600):        # per-user brute force is stopped by the DB lockout below
        log_event("account", username, ip, ua, False, "rate_limited")
        raise ApiError(429, "too_many_attempts")
    ts_gate(ip, ua, data, username)
    now = int(time.time())
    acc = db.one("SELECT * FROM accounts WHERE username=?", (username,))
    if acc and acc["locked_until"] > now:
        security.burn_time(password)
        log_event("account", username, ip, ua, False, "locked")
        raise ApiError(429, "too_many_attempts")
    if not acc or not security.verify_password(password, acc["password_hash"]):
        if acc:
            fails = acc["failed_attempts"] + 1
            if fails >= config.LOGIN_MAX_FAILS:
                db.execute("UPDATE accounts SET failed_attempts=0, locked_until=? WHERE id=?",
                           (now + config.LOGIN_LOCK_MINUTES * 60, acc["id"]))
            else:
                db.execute("UPDATE accounts SET failed_attempts=? WHERE id=?", (fails, acc["id"]))
        else:
            security.burn_time(password)
        log_event("account", username, ip, ua, False, "bad_credentials")
        raise ApiError(401, "invalid_credentials")
    if acc["status"] != "active":                         # only revealed after the password was right
        log_event("account", username, ip, ua, False, "account_" + acc["status"])
        raise ApiError(403, "account_disabled")
    db.execute("UPDATE accounts SET failed_attempts=0, locked_until=0, last_login=?, last_seen=?, last_ip=?, "
               "login_count=login_count+1 WHERE id=?", (now, now, ip[:64], acc["id"]))
    log_event("account", username, ip, ua, True, "login")
    token, csrf = _create_session(acc["id"], ip, ua)
    return token, {"username": acc["username"], "display": acc["display"] or acc["username"], "discord": acc["discord"], "csrf": csrf}


def update_profile(s, data):
    display = F("text", False, 40).clean("display", data.get("display")) or s["username"]
    discord = F("text", False, 60).clean("discord", data.get("discord"))
    db.execute("UPDATE accounts SET display=?, discord=? WHERE id=?", (display, discord, s["account_id"]))
    return {"username": s["username"], "display": display, "discord": discord}


def change_password(ip, ua, s, data):
    cur, new = str(data.get("current", ""))[:200], str(data.get("password", ""))
    if not security.limiter.hit("apw:" + str(s["account_id"]), 6, 900):
        raise ApiError(429, "too_many_attempts")
    row = db.one("SELECT password_hash FROM accounts WHERE id=?", (s["account_id"],))
    if not row or not security.verify_password(cur, row["password_hash"]):
        log_event("account", s["username"], ip, ua, False, "pw_change_bad_current")
        raise ApiError(401, "invalid_credentials")
    if password_problem(new, s["username"]):
        raise ApiError(400, "weak_account_password")
    db.execute("UPDATE accounts SET password_hash=? WHERE id=?", (security.hash_password(new), s["account_id"]))
    destroy_account_sessions(s["account_id"], except_hash=s["token_hash"])
    log_event("account", s["username"], ip, ua, True, "pw_changed")


def mine(s):
    aid = s["account_id"]
    return {
        "orders": db.query("SELECT id,product_name_ar,product_name_en,price,qty,status,created_at FROM orders "
                           "WHERE account_id=? ORDER BY id DESC LIMIT 50", (aid,)),
        "offers": db.query("SELECT id,item,qty,price,status,created_at FROM selloffers "
                           "WHERE account_id=? ORDER BY id DESC LIMIT 50", (aid,)),
    }


# ------------------------------------------------------------------- admin side
def admin_list(q="", status=""):
    sql, args = ("SELECT id,username,display,discord,status,login_count,last_login,last_seen,last_ip,admin_note,created_at,"
                 "(SELECT COUNT(*) FROM orders o WHERE o.account_id=accounts.id) AS orders,"
                 "(SELECT COUNT(*) FROM selloffers o WHERE o.account_id=accounts.id) AS offers FROM accounts WHERE 1=1"), []
    if q:
        sql += " AND (username LIKE ? ESCAPE '\\' OR display LIKE ? ESCAPE '\\' OR discord LIKE ? ESCAPE '\\')"
        like = "%" + q[:40].replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_") + "%"
        args += [like, like, like]
    if status in STATUSES:
        sql += " AND status=?"
        args.append(status)
    rows = db.query(sql + " ORDER BY last_seen DESC, id DESC LIMIT 500", args)
    now = int(time.time())
    for r in rows:
        r["online"] = now - r["last_seen"] <= ONLINE_WINDOW and bool(db.scalar(
            "SELECT 1 FROM account_sessions WHERE account_id=? AND expires_at>?", (r["id"], now)))
    return rows


def admin_detail(aid):
    a = db.one("SELECT id,username,display,discord,status,login_count,last_login,last_seen,last_ip,admin_note,created_at,locked_until "
               "FROM accounts WHERE id=?", (aid,))
    if not a:
        raise ApiError(404, "not_found")
    a["orders"] = db.query("SELECT id,product_name_ar,product_name_en,price,qty,status,created_at FROM orders WHERE account_id=? ORDER BY id DESC LIMIT 50", (aid,))
    a["offers"] = db.query("SELECT id,item,qty,price,status,created_at FROM selloffers WHERE account_id=? ORDER BY id DESC LIMIT 50", (aid,))
    a["logins"] = db.query("SELECT at,ip,ua,ok,reason FROM login_log WHERE kind='account' AND username=? ORDER BY id DESC LIMIT 20", (a["username"],))
    a["sessions"] = db.scalar("SELECT COUNT(*) FROM account_sessions WHERE account_id=? AND expires_at>?", (aid, int(time.time())))
    return a


def admin_update(aid, data):
    a = db.one("SELECT id FROM accounts WHERE id=?", (aid,))
    if not a:
        raise ApiError(404, "not_found")
    sets, args = [], []
    if "status" in data:
        if data["status"] not in STATUSES:
            raise ApiError(400, "invalid_field", field="status")
        sets.append("status=?"); args.append(data["status"])
    if "admin_note" in data:
        sets.append("admin_note=?"); args.append(F("long", False, 1000).clean("admin_note", data["admin_note"]))
    if "unlock" in data and data["unlock"]:
        sets.append("locked_until=0"); sets.append("failed_attempts=0")
    if sets:
        db.execute(f"UPDATE accounts SET {', '.join(sets)} WHERE id=?", (*args, aid))
    if data.get("status") in ("disabled", "banned"):
        destroy_account_sessions(aid)


def admin_reset_password(aid):
    """Set a random temporary password, kill all sessions, return it once."""
    a = db.one("SELECT id FROM accounts WHERE id=?", (aid,))
    if not a:
        raise ApiError(404, "not_found")
    pw = secrets.token_urlsafe(9) + "7"
    db.execute("UPDATE accounts SET password_hash=?, failed_attempts=0, locked_until=0 WHERE id=?", (security.hash_password(pw), aid))
    destroy_account_sessions(aid)
    return pw


def admin_delete(aid):
    db.execute("UPDATE orders SET account_id=NULL WHERE account_id=?", (aid,))
    db.execute("UPDATE selloffers SET account_id=NULL WHERE account_id=?", (aid,))
    db.execute("DELETE FROM account_sessions WHERE account_id=?", (aid,))
    db.execute("DELETE FROM accounts WHERE id=?", (aid,))


def security_log(kind="", ok="", limit=200):
    sql, args = "SELECT id,at,kind,username,ip,ua,ok,reason FROM login_log WHERE 1=1", []
    if kind in ("admin", "account"):
        sql += " AND kind=?"; args.append(kind)
    if ok in ("0", "1"):
        sql += " AND ok=?"; args.append(int(ok))
    return db.query(sql + " ORDER BY id DESC LIMIT ?", (*args, max(1, min(limit, 500))))


def counts():
    now = int(time.time())
    return {
        "accounts": db.scalar("SELECT COUNT(*) FROM accounts") or 0,
        "accounts_online": db.scalar("SELECT COUNT(DISTINCT s.account_id) FROM account_sessions s JOIN accounts a ON a.id=s.account_id "
                                     "WHERE s.expires_at>? AND a.last_seen>? AND a.status='active'", (now, now - ONLINE_WINDOW)) or 0,
        "failed_logins_24h": db.scalar("SELECT COUNT(*) FROM login_log WHERE ok=0 AND at>?", (now - 86400,)) or 0,
    }
