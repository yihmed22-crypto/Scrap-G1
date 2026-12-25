"""JSON API: request parsing, routing, public + admin endpoints."""
import hashlib
import hmac
import json
import re
import time
from http.cookies import SimpleCookie
from urllib.parse import parse_qs, urlparse

from . import accounts, cms, config, db, media, resources, security
from .resources import ApiError

COOKIE = "scrap_sid"
COOKIE_PATH = "/api/admin"


# ------------------------------------------------------------------ request
class Request:
    def __init__(self, environ):
        self.environ = environ
        self.method = environ["REQUEST_METHOD"].upper()
        self.path = environ.get("PATH_INFO", "/") or "/"
        q = parse_qs(environ.get("QUERY_STRING", ""), keep_blank_values=True)
        self.query = {k: v[-1] for k, v in q.items()}
        self._json = None
        self._session = False
        self.set_cookies = []

    def header(self, name, default=""):
        return self.environ.get("HTTP_" + name.upper().replace("-", "_"), default)

    @property
    def ip(self):
        if config.TRUST_PROXY and self.header("X-Real-IP"):
            return self.header("X-Real-IP")[:64]
        return self.environ.get("REMOTE_ADDR", "0.0.0.0")

    @property
    def cookies(self):
        c = SimpleCookie()
        try:
            c.load(self.header("Cookie"))
        except Exception:
            return {}
        return {k: m.value for k, m in c.items()}

    @property
    def secure(self):
        return config.SECURE_COOKIES

    def body(self, limit):
        try:
            length = int(self.environ.get("CONTENT_LENGTH") or 0)
        except ValueError:
            raise ApiError(400, "invalid_body")
        if length > limit:
            raise ApiError(413, "body_too_large")
        return self.environ["wsgi.input"].read(length) if length else b""

    def json(self):
        if self._json is None:
            raw = self.body(config.MAX_JSON_BYTES)
            try:
                self._json = json.loads(raw.decode("utf-8")) if raw else {}
            except (ValueError, UnicodeDecodeError):
                raise ApiError(400, "invalid_json")
            if not isinstance(self._json, dict):
                raise ApiError(400, "invalid_body")
        return self._json

    @property
    def session(self):
        if self._session is False:
            self._session = security.get_session(self.cookies.get(COOKIE, ""))
        return self._session


def respond(data, status=200, headers=None):
    body = json.dumps(data, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    h = [("Content-Type", "application/json; charset=utf-8")]
    h += headers or []
    return status, h, body


def public_json(req, data):
    """Public GET: revalidated via ETag so admin edits show up immediately."""
    status, h, body = respond(data)
    etag = '"' + hashlib.md5(body).hexdigest() + '"'
    h += [("ETag", etag), ("Cache-Control", "no-cache")]
    if req.header("If-None-Match") == etag:
        return 304, h, b""
    return status, h, body


# ------------------------------------------------------------------- router
ROUTES = []


def route(method, pattern, auth=False, owner=False, perm=None):
    rx = re.compile("^" + re.sub(r"<(\w+)>", r"(?P<\1>[^/]+)", pattern) + "$")

    def deco(fn):
        ROUTES.append((method, rx, fn, auth, owner, perm))
        return fn
    return deco


def check_origin(req):
    origin = req.header("Origin")
    if origin and urlparse(origin).netloc != req.header("Host"):
        raise ApiError(403, "bad_origin")


def dispatch(req):
    try:
        matched = False
        for method, rx, fn, auth, owner, perm in ROUTES:
            m = rx.match(req.path)
            if not m:
                continue
            matched = True
            if method != req.method and not (req.method == "HEAD" and method == "GET"):
                continue
            if req.method not in ("GET", "HEAD", "OPTIONS"):
                check_origin(req)
            if auth:
                s = req.session
                if not s:
                    raise ApiError(401, "unauthorized")
                if req.method not in ("GET", "HEAD"):
                    sent = req.header("X-CSRF-Token")
                    if not sent or not hmac.compare_digest(sent, s["csrf"]):
                        raise ApiError(403, "bad_csrf")
                if owner and s["role"] != "owner":
                    raise ApiError(403, "forbidden")
                s["perms"] = cms.perms_for(s)
                if perm:
                    cms.need(req, *((perm,) if isinstance(perm, str) else perm))
                if s["must_change"] and req.path not in (
                        "/api/admin/password", "/api/admin/me", "/api/admin/logout"):
                    raise ApiError(403, "password_change_required")
            result = fn(req, **m.groupdict())
            if isinstance(result, tuple):
                return result
            return respond(result)
        if matched:
            raise ApiError(405, "method_not_allowed")
        raise ApiError(404, "not_found")
    except ApiError as e:
        body = {"error": e.code, "message": e.message}
        body.update(e.extra)
        headers = []
        if e.status == 401:
            headers.append(("Set-Cookie", cookie_header("", clear=True, secure=req.secure)))
        return respond(body, e.status, headers)


def cookie_header(token, clear=False, secure=False):
    parts = [f"{COOKIE}={token}", f"Path={COOKIE_PATH}", "HttpOnly", "SameSite=Strict"]
    if clear:
        parts += ["Max-Age=0", "Expires=Thu, 01 Jan 1970 00:00:00 GMT"]
    else:
        parts.append(f"Max-Age={config.SESSION_HOURS * 3600}")
    if secure:
        parts.append("Secure")
    return "; ".join(parts)


# ------------------------------------------------------------- public: data
def categories_public():
    return db.query("SELECT id, slug, name_ar, name_en, icon FROM categories ORDER BY sort_order, id")


def menu_pages():
    return db.query("SELECT slug,title_ar,title_en FROM pages WHERE published=1 AND in_menu=1 "
                    "ORDER BY sort_order, id")


def boot_payload(draft=False):
    return {"settings": resources.get_settings(draft), "categories": categories_public(),
            "menu_pages": menu_pages()}


@route("GET", "/api/boot")
def boot(req):
    return public_json(req, boot_payload())


def _excerpt(summary, body):
    return summary or (body[:160].rsplit(" ", 1)[0] + "…" if len(body) > 160 else body)


def _news_item(r, full=False):
    out = {
        "id": r["id"], "title_ar": r["title_ar"], "title_en": r["title_en"],
        "summary_ar": _excerpt(r["summary_ar"], r["body_ar"]),
        "summary_en": _excerpt(r["summary_en"], r["body_en"]),
        "image": r["image"], "pinned": r["pinned"], "created_at": r["created_at"],
    }
    if full:
        out["body_ar"], out["body_en"] = r["body_ar"], r["body_en"]
    return out


PUB_NEWS = "published=1 AND publish_at<=CAST(strftime('%s','now') AS INTEGER)"


def _int(v, default, lo, hi):
    try:
        return max(lo, min(hi, int(v)))
    except (TypeError, ValueError):
        return default


@route("GET", "/api/news")
def news_list(req):
    limit, offset = _int(req.query.get("limit"), 9, 1, 50), _int(req.query.get("offset"), 0, 0, 100000)
    rows = db.query(
        f"SELECT * FROM news WHERE {PUB_NEWS} ORDER BY pinned DESC, created_at DESC LIMIT ? OFFSET ?",
        (limit, offset))
    total = db.scalar(f"SELECT COUNT(*) FROM news WHERE {PUB_NEWS}")
    return public_json(req, {"items": [_news_item(r) for r in rows], "total": total})


@route("GET", "/api/news/<id>")
def news_detail(req, id):
    row = db.one(f"SELECT * FROM news WHERE id=? AND {PUB_NEWS}", (_int(id, 0, 0, 10 ** 9),))
    if not row:
        raise ApiError(404, "not_found")
    return public_json(req, _news_item(row, full=True))


@route("GET", "/api/members")
def members_list(req):
    rows = db.query(
        "SELECT id,name,role_ar,role_en,bio_ar,bio_en,image,social_url FROM members "
        "WHERE active=1 ORDER BY sort_order, id")
    return public_json(req, {"items": rows})


PRODUCT_COLS = ("p.id,p.slug,p.name_ar,p.name_en,p.desc_ar,p.desc_en,p.price,p.rarity,p.image,"
                "p.stat_power,p.stat_speed,p.stat_range,p.stat_control,p.featured,p.created_at,"
                "c.slug AS category_slug,c.name_ar AS category_name_ar,c.name_en AS category_name_en")
RARITY_RANK = "CASE p.rarity WHEN 'legendary' THEN 5 WHEN 'epic' THEN 4 WHEN 'rare' THEN 3 WHEN 'uncommon' THEN 2 ELSE 1 END"
SORTS = {
    "new": "p.created_at DESC, p.id DESC",
    "price_asc": "p.price ASC, p.id",
    "price_desc": "p.price DESC, p.id",
    "rarity": RARITY_RANK + " DESC, p.price DESC",
    "name": "p.name_en COLLATE NOCASE ASC",
}


@route("GET", "/api/products")
def products_list(req):
    where, args = ["p.active=1"], []
    cat = req.query.get("category", "")
    if cat:
        where.append("c.slug=?")
        args.append(cat[:60])
    rarity = req.query.get("rarity", "")
    if rarity in resources.RARITIES:
        where.append("p.rarity=?")
        args.append(rarity)
    if req.query.get("featured") == "1":
        where.append("p.featured=1")
    q = req.query.get("q", "").strip()[:60]
    if q:
        like = "%" + q.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_") + "%"
        where.append("(p.name_ar LIKE ? ESCAPE '\\' OR p.name_en LIKE ? ESCAPE '\\')")
        args += [like, like]
    order = SORTS.get(req.query.get("sort", "new"), SORTS["new"])
    limit, offset = _int(req.query.get("limit"), 48, 1, 100), _int(req.query.get("offset"), 0, 0, 100000)
    base = " FROM products p JOIN categories c ON c.id=p.category_id WHERE " + " AND ".join(where)
    total = db.scalar("SELECT COUNT(*)" + base, args)
    rows = db.query(f"SELECT {PRODUCT_COLS}{base} ORDER BY {order} LIMIT ? OFFSET ?", (*args, limit, offset))
    return public_json(req, {"items": rows, "total": total})


@route("GET", "/api/products/<slug>")
def product_detail(req, slug):
    row = db.one(
        f"SELECT {PRODUCT_COLS} FROM products p JOIN categories c ON c.id=p.category_id "
        "WHERE p.slug=? AND p.active=1", (slug[:60],))
    if not row:
        raise ApiError(404, "not_found")
    related = db.query(
        f"SELECT {PRODUCT_COLS} FROM products p JOIN categories c ON c.id=p.category_id "
        "WHERE p.active=1 AND c.slug=? AND p.id<>? ORDER BY p.featured DESC, p.created_at DESC LIMIT 4",
        (row["category_slug"], row["id"]))
    return public_json(req, {"item": row, "related": related})


@route("POST", "/api/join")
def join(req):
    data = req.json()
    if str(data.get("website", "")).strip():  # honeypot: bots fill hidden fields; pretend success
        return {"ok": True}
    f = resources.F
    gamertag = f("text", True, 40).clean("gamertag", data.get("gamertag"))
    if len(gamertag) < 2:
        raise ApiError(400, "required_field", field="gamertag")
    discord = f("text", False, 60).clean("discord", data.get("discord"))
    message = f("long", False, 1000).clean("message", data.get("message"))
    # Only valid submissions count towards the limit (typos must not lock a real applicant out).
    if not security.limiter.hit("join:" + req.ip, 3, 3600):
        raise ApiError(429, "too_many_requests")
    lang = data.get("lang") if data.get("lang") in config.LANGS else config.DEFAULT_LANG
    db.execute(
        "INSERT INTO applications(gamertag,discord,message,lang,ip_hash,created_at) VALUES(?,?,?,?,?,?)",
        (gamertag, discord, message, lang, security.ip_hash(req.ip), int(time.time())))
    cms.notify_application({"gamertag": gamertag, "discord": discord})
    return {"ok": True}


@route("GET", "/api/pages/<slug>")
def page_detail(req, slug):
    row = db.one("SELECT slug,title_ar,title_en,body_ar,body_en,image,video_url,updated_at FROM pages "
                 "WHERE slug=? AND published=1", (slug[:60],))
    if not row:
        raise ApiError(404, "not_found")
    return public_json(req, row)


@route("GET", "/api/buylist")
def buylist_public(req):
    return {"items": db.query("SELECT id,name_ar,name_en,note_ar,note_en,price,image FROM buylist WHERE active=1 "
                              "ORDER BY sort_order ASC, id ASC LIMIT 200")}


@route("GET", "/api/guarantees")
def guarantees_public(req):
    return {"items": db.query("SELECT id,buyer,item_ar,item_en,note_ar,note_en,video_url,image FROM guarantees WHERE active=1 "
                              "ORDER BY sort_order ASC, id DESC LIMIT 100")}


@route("POST", "/api/orders")
def order_create(req):
    data = req.json()
    if str(data.get("website", "")).strip():
        return {"ok": True}
    o = cms.create_order(req.ip, data, account_session(req))
    return {"ok": True, "id": o["id"]}


@route("POST", "/api/sell-offers")
def sell_offer_create(req):
    data = req.json()
    if str(data.get("website", "")).strip():
        return {"ok": True}
    o = cms.create_sell_offer(req.ip, data, account_session(req))
    return {"ok": True, "id": o["id"]}


@route("POST", "/api/discord/interactions")
def discord_interactions(req):
    from . import discord_bot
    return discord_bot.interactions(req)


@route("POST", "/api/hit")
def hit(req):
    if security.limiter.hit("hit:" + req.ip, 120, 60):
        cms.record_hit(req.ip, req.header("User-Agent"), str(req.json().get("path", "")))
    return {"ok": True}


# ------------------------------------------------------------- admin: auth
def _user_payload(s, csrf=True):
    out = {"username": s["username"], "role": s["role"], "must_change": bool(s["must_change"]),
           "perms": s.get("perms") or cms.perms_for(s)}
    if csrf:
        out["csrf"] = s["csrf"]
    return out


# --------------------------------------------------------- visitor accounts
def acct_cookie(token, clear=False, secure=False):
    parts = [f"{accounts.ACCOUNT_COOKIE}={token}", "Path=/", "HttpOnly", "SameSite=Strict"]
    if clear:
        parts += ["Max-Age=0", "Expires=Thu, 01 Jan 1970 00:00:00 GMT"]
    else:
        parts.append(f"Max-Age={accounts.SESSION_DAYS * 86400}")
    if secure:
        parts.append("Secure")
    return "; ".join(parts)


def account_session(req):
    """The signed-in visitor account for this request (or None). Mutating calls must carry the CSRF token."""
    s = accounts.get_session(req.cookies.get(accounts.ACCOUNT_COOKIE, ""))
    if s and req.method not in ("GET", "HEAD"):
        sent = req.header("X-CSRF-Token")
        if not sent or not hmac.compare_digest(sent, s["csrf"]):
            raise ApiError(403, "bad_csrf")
    return s


def need_account(req):
    s = account_session(req)
    if not s:
        raise ApiError(401, "login_required")
    return s


@route("POST", "/api/account/register")
def account_register(req):
    data = req.json()
    if str(data.get("website", "")).strip():
        return {"ok": True}
    token, me = accounts.register(req.ip, req.header("User-Agent"), data)
    return respond({"account": me}, 201, [("Set-Cookie", acct_cookie(token, secure=req.secure))])


@route("POST", "/api/account/login")
def account_login(req):
    token, me = accounts.login(req.ip, req.header("User-Agent"), req.json())
    return respond({"account": me}, 200, [("Set-Cookie", acct_cookie(token, secure=req.secure))])


@route("POST", "/api/account/logout")
def account_logout(req):
    accounts.destroy_session(req.cookies.get(accounts.ACCOUNT_COOKIE, ""))
    return respond({"ok": True}, 200, [("Set-Cookie", acct_cookie("", clear=True, secure=req.secure))])


@route("GET", "/api/account/me")
def account_me(req):
    s = accounts.get_session(req.cookies.get(accounts.ACCOUNT_COOKIE, ""))
    return respond({"account": accounts.public(s) if s else None, "login_required": cms.login_required(),
                    "turnstile": accounts.ts_site_key()},
                   200, [("Cache-Control", "no-store")])


@route("PUT", "/api/account/profile")
def account_profile(req):
    s = need_account(req)
    return {"account": {**accounts.update_profile(s, req.json()), "csrf": s["csrf"]}}


@route("PUT", "/api/account/password")
def account_password(req):
    s = need_account(req)
    accounts.change_password(req.ip, req.header("User-Agent"), s, req.json())
    return {"ok": True}


@route("GET", "/api/account/mine")
def account_mine(req):
    return respond(accounts.mine(need_account(req)), 200, [("Cache-Control", "no-store")])


# admin side: accounts + security log (owner only)
@route("GET", "/api/admin/accounts", auth=True, owner=True)
def admin_accounts(req):
    return {"items": accounts.admin_list(req.query.get("q", "").strip(), req.query.get("status", ""))}


@route("GET", "/api/admin/accounts/<id>", auth=True, owner=True)
def admin_account_get(req, id):
    return accounts.admin_detail(_int(id, 0, 0, 10 ** 9))


@route("PUT", "/api/admin/accounts/<id>", auth=True, owner=True)
def admin_account_put(req, id):
    aid = _int(id, 0, 0, 10 ** 9)
    accounts.admin_update(aid, req.json())
    cms.log(req.session, "update", "accounts", aid, "account #" + str(aid))
    return accounts.admin_detail(aid)


@route("POST", "/api/admin/accounts/<id>/password", auth=True, owner=True)
def admin_account_reset(req, id):
    aid = _int(id, 0, 0, 10 ** 9)
    pw = accounts.admin_reset_password(aid)
    cms.log(req.session, "reset_password", "accounts", aid, "account #" + str(aid))
    return {"password": pw}


@route("DELETE", "/api/admin/accounts/<id>", auth=True, owner=True)
def admin_account_delete(req, id):
    aid = _int(id, 0, 0, 10 ** 9)
    accounts.admin_delete(aid)
    cms.log(req.session, "delete", "accounts", aid, "account #" + str(aid))
    return {"ok": True}


@route("GET", "/api/admin/turnstile", auth=True, owner=True)
def admin_turnstile_get(req):
    return accounts.ts_config()


@route("PUT", "/api/admin/turnstile", auth=True, owner=True)
def admin_turnstile_put(req):
    accounts.ts_save(req.json())
    cms.log(req.session, "update", "turnstile", "", "Turnstile")
    return accounts.ts_config()


@route("POST", "/api/admin/turnstile/test", auth=True, owner=True)
def admin_turnstile_test(req):
    return accounts.ts_test()


@route("GET", "/api/admin/security-log", auth=True, owner=True)
def admin_security_log(req):
    return {"items": accounts.security_log(req.query.get("kind", ""), req.query.get("ok", ""))}


@route("POST", "/api/admin/login")
def login(req):
    data = req.json()
    username = str(data.get("username", "")).strip()[:64]
    password = str(data.get("password", ""))[:200]
    lim = security.limiter
    ua = req.header("User-Agent")
    if not lim.hit("login-ip:" + req.ip, 20, 600) or not lim.hit("login-user:" + username.lower(), 8, 900):
        accounts.log_event("admin", username, req.ip, ua, False, "rate_limited")
        raise ApiError(429, "too_many_attempts")
    now = int(time.time())
    user = db.one("SELECT * FROM users WHERE username=?", (username,))
    if user and user["locked_until"] > now:
        security.burn_time(password)
        accounts.log_event("admin", username, req.ip, ua, False, "locked")
        raise ApiError(429, "too_many_attempts")
    if not user or not security.verify_password(password, user["password_hash"]):
        accounts.log_event("admin", username, req.ip, ua, False, "bad_credentials")
        if user:
            fails = user["failed_attempts"] + 1
            if fails >= config.LOGIN_MAX_FAILS:
                db.execute("UPDATE users SET failed_attempts=0, locked_until=? WHERE id=?",
                           (now + config.LOGIN_LOCK_MINUTES * 60, user["id"]))
            else:
                db.execute("UPDATE users SET failed_attempts=? WHERE id=?", (fails, user["id"]))
        else:
            security.burn_time(password)
        raise ApiError(401, "invalid_credentials")
    db.execute("UPDATE users SET failed_attempts=0, locked_until=0, last_login=? WHERE id=?", (now, user["id"]))
    accounts.log_event("admin", username, req.ip, ua, True, "login")
    security.purge_expired()
    token, csrf = security.create_session(user["id"], req.ip, req.header("User-Agent"))
    s = {"username": user["username"], "role": user["role"], "must_change": user["must_change"], "csrf": csrf,
         "user_id": user["id"]}
    return respond(_user_payload(s), 200, [("Set-Cookie", cookie_header(token, secure=req.secure))])


@route("POST", "/api/admin/logout", auth=True)
def logout(req):
    security.destroy_session(req.cookies.get(COOKIE, ""))
    return respond({"ok": True}, 200, [("Set-Cookie", cookie_header("", clear=True, secure=req.secure))])


@route("GET", "/api/admin/me", auth=True)
def me(req):
    req.session["perms"] = cms.perms_for(req.session)
    return respond(_user_payload(req.session), 200, [("Cache-Control", "no-store")])


@route("POST", "/api/admin/password", auth=True)
def change_password(req):
    s, data = req.session, req.json()
    current, new = str(data.get("current_password", ""))[:200], str(data.get("new_password", ""))[:200]
    if not security.limiter.hit("pw:" + str(s["user_id"]), 6, 900):
        raise ApiError(429, "too_many_attempts")
    user = db.one("SELECT * FROM users WHERE id=?", (s["user_id"],))
    if not security.verify_password(current, user["password_hash"]):
        raise ApiError(400, "wrong_password")
    if security.password_problem(new) or new == current:
        raise ApiError(400, "weak_password")
    db.execute("UPDATE users SET password_hash=?, must_change=0 WHERE id=?",
               (security.hash_password(new), user["id"]))
    security.destroy_user_sessions(user["id"], except_hash=s["token_hash"])
    return {"ok": True}


# ------------------------------------------------------------ admin: users
USERNAME_RE = re.compile(r"^[A-Za-z0-9_.-]{3,32}$")


@route("GET", "/api/admin/users", auth=True, owner=True)
def users_list(req):
    return {"items": db.query("SELECT id,username,role,role_id,must_change,created_at,last_login FROM users ORDER BY id")}


@route("POST", "/api/admin/users", auth=True, owner=True)
def users_create(req):
    d = req.json()
    username, pw = str(d.get("username", "")).strip(), str(d.get("password", ""))
    if not USERNAME_RE.match(username):
        raise ApiError(400, "invalid_field", field="username")
    if security.password_problem(pw):
        raise ApiError(400, "weak_password")
    if db.scalar("SELECT 1 FROM users WHERE username=?", (username,)):
        raise ApiError(409, "username_taken")
    role_id = _role_id(d.get("role_id"))
    id_ = db.execute("INSERT INTO users(username,password_hash,role,role_id,must_change,created_at) VALUES(?,?,?,?,?,?)",
                     (username, security.hash_password(pw), "admin", role_id, 1, int(time.time())))
    cms.log(req.session, "create", "users", id_, username)
    return {"id": id_}


def _role_id(v):
    if v in (None, "", 0):
        return None
    rid = _int(v, 0, 0, 10 ** 9)
    if not db.scalar("SELECT 1 FROM roles WHERE id=?", (rid,)):
        raise ApiError(400, "invalid_field", field="role_id")
    return rid


@route("PUT", "/api/admin/users/<id>", auth=True, owner=True)
def users_reset(req, id):
    d = req.json()
    uid, pw = _int(id, 0, 0, 10 ** 9), str(d.get("password", ""))
    target = db.one("SELECT username, role FROM users WHERE id=?", (uid,))
    if not target:
        raise ApiError(404, "not_found")
    if "role_id" in d:
        if target["role"] == "owner":
            raise ApiError(400, "invalid_field", field="role_id")
        db.execute("UPDATE users SET role_id=? WHERE id=?", (_role_id(d.get("role_id")), uid))
        security.destroy_user_sessions(uid)
        cms.log(req.session, "update", "users", uid, target["username"] + " (role)")
        if not pw:
            return {"ok": True}
    if security.password_problem(pw):
        raise ApiError(400, "weak_password")
    db.execute("UPDATE users SET password_hash=?, must_change=1, failed_attempts=0, locked_until=0 WHERE id=?",
               (security.hash_password(pw), uid))
    security.destroy_user_sessions(uid)
    cms.log(req.session, "update", "users", uid, target["username"] + " (password)")
    return {"ok": True}


@route("DELETE", "/api/admin/users/<id>", auth=True, owner=True)
def users_delete(req, id):
    uid = _int(id, 0, 0, 10 ** 9)
    if uid == req.session["user_id"]:
        raise ApiError(400, "cannot_delete_self")
    target = db.one("SELECT username, role FROM users WHERE id=?", (uid,))
    if not target:
        raise ApiError(404, "not_found")
    if target["role"] == "owner":
        raise ApiError(400, "cannot_delete_owner")
    db.execute("DELETE FROM users WHERE id=?", (uid,))
    cms.log(req.session, "delete", "users", uid, target["username"])
    return {"ok": True}


# ----------------------------------------------------- admin: stats/settings
@route("GET", "/api/admin/stats", auth=True)
def stats(req):
    return cms.full_stats()


def _settings_view():
    return {"settings": resources.get_settings(draft=True), "pending": resources.pending_keys()}


@route("GET", "/api/admin/settings", auth=True, perm=("settings", "design"))
def settings_get(req):
    return _settings_view()


@route("PUT", "/api/admin/settings", auth=True, perm=("settings", "design"))
def settings_put(req):
    data = req.json()
    keys = set(data) if isinstance(data, dict) else set()
    have = set(req.session["perms"])
    for k in keys:
        if ("design" if k in resources.DESIGN_KEYS else "settings") not in have:
            raise ApiError(403, "forbidden", field=k)
    resources.save_settings(data)
    return _settings_view()


@route("POST", "/api/admin/publish", auth=True, perm="publish")
def settings_publish(req):
    before, after = resources.publish_settings()
    if before or after:
        cms.log(req.session, "publish", "settings", "", ", ".join(sorted(after))[:180], before, after)
    return {"published": sorted(after), **_settings_view()}


@route("POST", "/api/admin/discard", auth=True, perm="publish")
def settings_discard(req):
    n = resources.discard_draft()
    if n:
        cms.log(req.session, "discard", "settings", "", f"{n} keys")
    return _settings_view()


@route("GET", "/api/admin/preview-boot", auth=True)
def preview_boot(req):
    return boot_payload(draft=True)


# ------------------------------------------------------------ admin: media
@route("GET", "/api/admin/media", auth=True)
def media_list(req):
    rows = db.query("SELECT id,filename,original,mime,size,created_at FROM media WHERE mime LIKE 'image/%' ORDER BY created_at DESC")
    for r in rows:
        r["url"] = "/uploads/" + r["filename"]
    return {"items": rows, "bundled": media.bundled_art()}


@route("POST", "/api/admin/media", auth=True, perm="media")
def media_upload(req):
    data = req.body(config.MAX_UPLOAD_BYTES + 1)
    return media.save_upload(data, req.query.get("name", ""))


@route("POST", "/api/admin/media-video", auth=True, perm="products")
def media_upload_video(req):
    data = req.body(config.MAX_VIDEO_BYTES + 1)
    return media.save_video(data, req.query.get("name", ""))


@route("DELETE", "/api/admin/media/<id>", auth=True, perm="media")
def media_delete(req, id):
    media.delete_media(_int(id, 0, 0, 10 ** 9), force=req.query.get("force") == "1")
    return {"ok": True}


# ------------------------------------------------- admin: generic resources
RES_PERM = {"news": "news", "members": "members", "categories": "products", "products": "products",
            "applications": "applications", "pages": "pages", "orders": "orders", "buylist": "products", "selloffers": "orders",
            "guarantees": "products"}


def _register_resource(res):
    base = f"/api/admin/{res.name}"
    perm = RES_PERM[res.name]

    @route("GET", base, auth=True, perm=perm)
    def _list(req, _r=res):
        return {"items": _r.list(req.query)}

    @route("GET", base + "/<id>", auth=True, perm=perm)
    def _get(req, id, _r=res):
        return _r.get(_int(id, 0, 0, 10 ** 9))

    if res.name not in resources.READ_ONLY_CREATE:
        @route("POST", base, auth=True, perm=perm)
        def _create(req, _r=res):
            row = _r.create(req.json())
            cms.log(req.session, "create", _r.name, row["id"], cms.label_of(row), None, row)
            return respond(row, 201)

    @route("PUT", base + "/<id>", auth=True, perm=perm)
    def _update(req, id, _r=res):
        rid = _int(id, 0, 0, 10 ** 9)
        before = _r.get(rid)
        row = _r.update(rid, req.json())
        cms.log(req.session, "update", _r.name, rid, cms.label_of(row), before, row)
        return row

    @route("DELETE", base + "/<id>", auth=True, perm=perm)
    def _delete(req, id, _r=res):
        rid = _int(id, 0, 0, 10 ** 9)
        before = _r.get(rid)
        _r.delete(rid)
        cms.log(req.session, "delete", _r.name, rid, cms.label_of(before), before, None)
        return {"ok": True}


for _res in resources.ALL:
    _register_resource(_res)


# ------------------------------------------------------- admin: roles/ranks
def _role_view(r):
    try:
        r["permissions"] = json.loads(r["permissions"])
    except ValueError:
        r["permissions"] = []
    r["users"] = db.scalar("SELECT COUNT(*) FROM users WHERE role_id=?", (r["id"],))
    return r


@route("GET", "/api/admin/roles", auth=True, owner=True)
def roles_list(req):
    return {"items": [_role_view(r) for r in db.query("SELECT * FROM roles ORDER BY id")], "all": list(cms.PERMS)}


def _role_fields(d):
    f = resources.F
    return (f("text", True, 60).clean("name_ar", d.get("name_ar")), f("text", True, 60).clean("name_en", d.get("name_en")),
            json.dumps(cms.clean_perms(d.get("permissions", []))))


@route("POST", "/api/admin/roles", auth=True, owner=True)
def roles_create(req):
    ar, en, perms = _role_fields(req.json())
    rid = db.execute("INSERT INTO roles(name_ar,name_en,permissions,is_system,created_at) VALUES(?,?,?,0,?)",
                     (ar, en, perms, int(time.time())))
    row = db.one("SELECT * FROM roles WHERE id=?", (rid,))
    cms.log(req.session, "create", "roles", rid, en, None, row)
    return respond(_role_view(row), 201)


@route("PUT", "/api/admin/roles/<id>", auth=True, owner=True)
def roles_update(req, id):
    rid = _int(id, 0, 0, 10 ** 9)
    before = db.one("SELECT * FROM roles WHERE id=?", (rid,))
    if not before:
        raise ApiError(404, "not_found")
    ar, en, perms = _role_fields(req.json())
    db.execute("UPDATE roles SET name_ar=?, name_en=?, permissions=? WHERE id=?", (ar, en, perms, rid))
    cms.log(req.session, "update", "roles", rid, en, before, db.one("SELECT * FROM roles WHERE id=?", (rid,)))
    return _role_view(db.one("SELECT * FROM roles WHERE id=?", (rid,)))


@route("DELETE", "/api/admin/roles/<id>", auth=True, owner=True)
def roles_delete(req, id):
    rid = _int(id, 0, 0, 10 ** 9)
    before = db.one("SELECT * FROM roles WHERE id=?", (rid,))
    if not before:
        raise ApiError(404, "not_found")
    if db.scalar("SELECT COUNT(*) FROM users WHERE role_id=?", (rid,)):
        raise ApiError(409, "role_in_use")
    db.execute("DELETE FROM roles WHERE id=?", (rid,))
    cms.log(req.session, "delete", "roles", rid, before["name_en"], before, None)
    return {"ok": True}


# ----------------------------------------------------------- admin: audit
@route("GET", "/api/admin/audit", auth=True, perm="audit")
def audit_get(req):
    return {"items": cms.audit_list(_int(req.query.get("limit"), 100, 1, 300), _int(req.query.get("offset"), 0, 0, 10 ** 6),
                                    req.query.get("entity", "")[:30])}


@route("POST", "/api/admin/audit/<id>/undo", auth=True, perm="audit")
def audit_undo(req, id):
    cms.undo(req.session, _int(id, 0, 0, 10 ** 9))
    return {"ok": True}


# ---------------------------------------------------------- admin: backup
@route("GET", "/api/admin/backup", auth=True, perm="backup")
def backup_download(req):
    data = cms.make_backup()
    cms.log(req.session, "backup", "backup", "", f"{len(data) // 1024} KB")
    name = time.strftime("scrap-backup-%Y%m%d-%H%M%S.zip", time.gmtime())
    return 200, [("Content-Type", "application/zip"),
                 ("Content-Disposition", f'attachment; filename="{name}"')], data


@route("POST", "/api/admin/restore", auth=True, perm="backup")
def backup_restore(req):
    return cms.restore_backup(req.body(cms.MAX_RESTORE), req.session)


# ---------------------------------------------------------- admin: discord
@route("GET", "/api/admin/discord", auth=True, perm="discord")
def discord_get(req):
    return cms.private_all()


@route("PUT", "/api/admin/discord", auth=True, perm="discord")
def discord_put(req):
    cms.private_save(req.json())
    cms.log(req.session, "update", "discord", "", "discord settings")
    return cms.private_all()


@route("POST", "/api/admin/discord/test", auth=True, perm="discord")
def discord_test(req):
    sample = {"id": 0, "product_name_ar": "منتج تجريبي", "product_name_en": "Test item", "qty": 1, "price": 100,
              "buyer": req.session["username"], "discord": "", "note": "test", "lang": req.json().get("lang", "ar")
              if req.json().get("lang") in config.LANGS else "ar"}
    if not db.scalar("SELECT value FROM private_settings WHERE key='discord_webhook'"):
        raise ApiError(400, "no_webhook")
    status = cms.post_webhook(cms.render_message(sample), cms.private_get("discord_mention"))
    return {"status": status, "ok": status == "ok"}
