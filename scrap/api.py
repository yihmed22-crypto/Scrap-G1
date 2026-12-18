"""JSON API: request parsing, routing, public + admin endpoints."""
import hashlib
import hmac
import json
import re
import time
from http.cookies import SimpleCookie
from urllib.parse import parse_qs, urlparse

from . import config, db, media, resources, security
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


def route(method, pattern, auth=False, owner=False):
    rx = re.compile("^" + re.sub(r"<(\w+)>", r"(?P<\1>[^/]+)", pattern) + "$")

    def deco(fn):
        ROUTES.append((method, rx, fn, auth, owner))
        return fn
    return deco


def check_origin(req):
    origin = req.header("Origin")
    if origin and urlparse(origin).netloc != req.header("Host"):
        raise ApiError(403, "bad_origin")


def dispatch(req):
    try:
        matched = False
        for method, rx, fn, auth, owner in ROUTES:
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


@route("GET", "/api/boot")
def boot(req):
    return public_json(req, {"settings": resources.get_settings(), "categories": categories_public()})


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


def _int(v, default, lo, hi):
    try:
        return max(lo, min(hi, int(v)))
    except (TypeError, ValueError):
        return default


@route("GET", "/api/news")
def news_list(req):
    limit, offset = _int(req.query.get("limit"), 9, 1, 50), _int(req.query.get("offset"), 0, 0, 100000)
    rows = db.query(
        "SELECT * FROM news WHERE published=1 ORDER BY pinned DESC, created_at DESC LIMIT ? OFFSET ?",
        (limit, offset))
    total = db.scalar("SELECT COUNT(*) FROM news WHERE published=1")
    return public_json(req, {"items": [_news_item(r) for r in rows], "total": total})


@route("GET", "/api/news/<id>")
def news_detail(req, id):
    row = db.one("SELECT * FROM news WHERE id=? AND published=1", (_int(id, 0, 0, 10 ** 9),))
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
    return {"ok": True}


# ------------------------------------------------------------- admin: auth
def _user_payload(s, csrf=True):
    out = {"username": s["username"], "role": s["role"], "must_change": bool(s["must_change"])}
    if csrf:
        out["csrf"] = s["csrf"]
    return out


@route("POST", "/api/admin/login")
def login(req):
    data = req.json()
    username = str(data.get("username", "")).strip()[:64]
    password = str(data.get("password", ""))[:200]
    lim = security.limiter
    if not lim.hit("login-ip:" + req.ip, 20, 600) or not lim.hit("login-user:" + username.lower(), 8, 900):
        raise ApiError(429, "too_many_attempts")
    now = int(time.time())
    user = db.one("SELECT * FROM users WHERE username=?", (username,))
    if user and user["locked_until"] > now:
        security.burn_time(password)
        raise ApiError(429, "too_many_attempts")
    if not user or not security.verify_password(password, user["password_hash"]):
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
    security.purge_expired()
    token, csrf = security.create_session(user["id"], req.ip, req.header("User-Agent"))
    s = {"username": user["username"], "role": user["role"], "must_change": user["must_change"], "csrf": csrf}
    return respond(_user_payload(s), 200, [("Set-Cookie", cookie_header(token, secure=req.secure))])


@route("POST", "/api/admin/logout", auth=True)
def logout(req):
    security.destroy_session(req.cookies.get(COOKIE, ""))
    return respond({"ok": True}, 200, [("Set-Cookie", cookie_header("", clear=True, secure=req.secure))])


@route("GET", "/api/admin/me", auth=True)
def me(req):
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
    return {"items": db.query("SELECT id,username,role,must_change,created_at,last_login FROM users ORDER BY id")}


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
    id_ = db.execute("INSERT INTO users(username,password_hash,role,must_change,created_at) VALUES(?,?,?,?,?)",
                     (username, security.hash_password(pw), "admin", 1, int(time.time())))
    return {"id": id_}


@route("PUT", "/api/admin/users/<id>", auth=True, owner=True)
def users_reset(req, id):
    uid, pw = _int(id, 0, 0, 10 ** 9), str(req.json().get("password", ""))
    if not db.scalar("SELECT 1 FROM users WHERE id=?", (uid,)):
        raise ApiError(404, "not_found")
    if security.password_problem(pw):
        raise ApiError(400, "weak_password")
    db.execute("UPDATE users SET password_hash=?, must_change=1, failed_attempts=0, locked_until=0 WHERE id=?",
               (security.hash_password(pw), uid))
    security.destroy_user_sessions(uid)
    return {"ok": True}


@route("DELETE", "/api/admin/users/<id>", auth=True, owner=True)
def users_delete(req, id):
    uid = _int(id, 0, 0, 10 ** 9)
    if uid == req.session["user_id"]:
        raise ApiError(400, "cannot_delete_self")
    if not db.scalar("SELECT 1 FROM users WHERE id=?", (uid,)):
        raise ApiError(404, "not_found")
    db.execute("DELETE FROM users WHERE id=?", (uid,))
    return {"ok": True}


# ----------------------------------------------------- admin: stats/settings
@route("GET", "/api/admin/stats", auth=True)
def stats(req):
    c = lambda sql: db.scalar(sql)
    return {
        "news": c("SELECT COUNT(*) FROM news"),
        "members": c("SELECT COUNT(*) FROM members"),
        "products": c("SELECT COUNT(*) FROM products"),
        "categories": c("SELECT COUNT(*) FROM categories"),
        "applications_new": c("SELECT COUNT(*) FROM applications WHERE status='new'"),
        "media": c("SELECT COUNT(*) FROM media"),
        "latest_applications": db.query(
            "SELECT id,gamertag,discord,status,created_at FROM applications ORDER BY created_at DESC LIMIT 5"),
    }


@route("GET", "/api/admin/settings", auth=True)
def settings_get(req):
    return {"settings": resources.get_settings()}


@route("PUT", "/api/admin/settings", auth=True)
def settings_put(req):
    resources.save_settings(req.json())
    return {"settings": resources.get_settings()}


# ------------------------------------------------------------ admin: media
@route("GET", "/api/admin/media", auth=True)
def media_list(req):
    rows = db.query("SELECT id,filename,original,mime,size,created_at FROM media ORDER BY created_at DESC")
    for r in rows:
        r["url"] = "/uploads/" + r["filename"]
    return {"items": rows, "bundled": media.bundled_art()}


@route("POST", "/api/admin/media", auth=True)
def media_upload(req):
    data = req.body(config.MAX_UPLOAD_BYTES + 1)
    return media.save_upload(data, req.query.get("name", ""))


@route("DELETE", "/api/admin/media/<id>", auth=True)
def media_delete(req, id):
    media.delete_media(_int(id, 0, 0, 10 ** 9), force=req.query.get("force") == "1")
    return {"ok": True}


# ------------------------------------------------- admin: generic resources
def _register_resource(res):
    base = f"/api/admin/{res.name}"

    @route("GET", base, auth=True)
    def _list(req, _r=res):
        return {"items": _r.list(req.query)}

    @route("GET", base + "/<id>", auth=True)
    def _get(req, id, _r=res):
        return _r.get(_int(id, 0, 0, 10 ** 9))

    if res.name not in resources.READ_ONLY_CREATE:
        @route("POST", base, auth=True)
        def _create(req, _r=res):
            return respond(_r.create(req.json()), 201)

    @route("PUT", base + "/<id>", auth=True)
    def _update(req, id, _r=res):
        return _r.update(_int(id, 0, 0, 10 ** 9), req.json())

    @route("DELETE", base + "/<id>", auth=True)
    def _delete(req, id, _r=res):
        _r.delete(_int(id, 0, 0, 10 ** 9))
        return {"ok": True}


for _res in resources.ALL:
    _register_resource(_res)
