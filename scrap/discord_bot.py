"""Discord shop via HTTP interactions (slash command /shop).

No always-on bot and no outbound connection is needed: Discord POSTs each interaction to
/api/discord/interactions and we answer in the HTTP reply. Requests are authenticated with
Ed25519 (RFC 8032). The standard library has no Ed25519, so a small pure-Python verifier is included
(verification only; the public key is not secret).
"""
import hashlib
import json
import re
import time

from . import cms, config, db, security
from .resources import ApiError

# ----------------------------------------------------------------- Ed25519 verify (RFC 8032)
_P = 2 ** 255 - 19
_Q = 2 ** 252 + 27742317777372353535851937790883648493
_D = -121665 * pow(121666, _P - 2, _P) % _P
_I = pow(2, (_P - 1) // 4, _P)


def _recover_x(y, sign):
    if y >= _P:
        return None
    x2 = (y * y - 1) * pow(_D * y * y + 1, _P - 2, _P) % _P
    if x2 == 0:
        return None if sign else 0
    x = pow(x2, (_P + 3) // 8, _P)
    if (x * x - x2) % _P:
        x = x * _I % _P
    if (x * x - x2) % _P:
        return None
    if (x & 1) != sign:
        x = _P - x
    return x


_GY = 4 * pow(5, _P - 2, _P) % _P
_GX = _recover_x(_GY, 0)
_G = (_GX, _GY, 1, _GX * _GY % _P)


def _add(a, b):
    A = (a[1] - a[0]) * (b[1] - b[0]) % _P
    B = (a[1] + a[0]) * (b[1] + b[0]) % _P
    C = 2 * a[3] * b[3] * _D % _P
    D = 2 * a[2] * b[2] % _P
    E, F, G, H = B - A, D - C, D + C, B + A
    return (E * F % _P, G * H % _P, F * G % _P, E * H % _P)


def _mul(s, pt):
    q = (0, 1, 1, 0)
    while s:
        if s & 1:
            q = _add(q, pt)
        pt = _add(pt, pt)
        s >>= 1
    return q


def _eq(a, b):
    return (a[0] * b[2] - b[0] * a[2]) % _P == 0 and (a[1] * b[2] - b[1] * a[2]) % _P == 0


def _decode(s):
    if len(s) != 32:
        return None
    y = int.from_bytes(s, "little")
    sign = y >> 255
    y &= (1 << 255) - 1
    x = _recover_x(y, sign)
    if x is None:
        return None
    return (x, y, 1, x * y % _P)


def ed25519_verify(public_key, message, signature):
    try:
        if len(public_key) != 32 or len(signature) != 64:
            return False
        A = _decode(public_key)
        R = _decode(signature[:32])
        if A is None or R is None:
            return False
        s = int.from_bytes(signature[32:], "little")
        if s >= _Q:
            return False
        h = int.from_bytes(hashlib.sha512(signature[:32] + public_key + message).digest(), "little") % _Q
        return _eq(_mul(s, _G), _add(R, _mul(h, A)))
    except Exception:
        return False


# ------------------------------------------------------------------------ settings
KEY_RE = re.compile(r"^[0-9a-fA-F]{64}$")


def public_key():
    return cms.private_get("discord_public_key").strip().lower()


# ------------------------------------------------------------------ interaction logic
EPHEMERAL = 64
RARITY_AR = {"common": "عادي", "uncommon": "غير شائع", "rare": "نادر", "epic": "ملحمي", "legendary": "أسطوري"}
TXT = {
    "ar": {"title": "متجر سكراب", "pick": "اختر منتجاً", "empty": "لا توجد منتجات حالياً.", "soon": "سيتم افتتاح المتجر قريباً",
           "order": "اطلب الآن", "site": "افتح في الموقع", "ign": "اسمك باللعبة", "note": "ملاحظة (اختياري)",
           "ok": "✅ تم استلام طلبك رقم #{id}. سنتواصل معك بتذكرة على ديسكورد.", "err": "تعذّر إرسال الطلب، جرّب لاحقاً.",
           "limit": "طلبات كثيرة، انتظر قليلاً.", "gone": "هذا المنتج غير متوفر.", "coin": "$", "price": "السعر", "buy": "نشتري منك", "buy_title": "قائمة الشراء: نشتري منكم", "buy_empty": "ما في قائمة شراء حاليًا.", "buy_how": "للبيع افتح تذكرة أو تواصل مع الإدارة."},
    "en": {"title": "SCRAP Shop", "pick": "Pick an item", "empty": "No items yet.", "soon": "The shop opens soon",
           "order": "Order now", "site": "Open on the site", "ign": "Your in-game name", "note": "Note (optional)",
           "ok": "✅ Order #{id} received. We'll contact you with a Discord ticket.", "err": "Could not send the order, try later.",
           "limit": "Too many orders, wait a bit.", "gone": "This item is unavailable.", "coin": "$", "price": "Price", "buy": "We buy", "buy_title": "Buy list: we buy from you", "buy_empty": "No buy list right now.", "buy_how": "To sell, open a ticket or contact the staff."},
}


def _lang(it):
    return "ar"  # the in-Discord shop is Arabic-only


def _coin(lang):
    return cms.currency(lang)


def _name(p, lang):
    return (p["name_" + lang] or p["name_ar"] or p["name_en"])[:100]


def _msg(content=None, embeds=None, components=None, ephemeral=True):
    d = {}
    if content:
        d["content"] = content
    if embeds:
        d["embeds"] = embeds
    if components:
        d["components"] = components
    if ephemeral:
        d["flags"] = EPHEMERAL
    return {"type": 4, "data": d}


def _soon():
    return cms.resources.get_settings().get("shop_soon", {"en": "0"}).get("en", "0") == "1"


def _shop(it, lang, category):
    T = TXT[lang]
    if _soon():
        return _msg(T["soon"])
    sql = "SELECT p.slug,p.name_ar,p.name_en,p.price,p.rarity FROM products p"
    args = []
    if category:
        sql += " JOIN categories c ON c.id=p.category_id WHERE p.active=1 AND c.slug=?"
        args.append(str(category)[:40])
    else:
        sql += " WHERE p.active=1"
    sql += " ORDER BY p.featured DESC, p.created_at DESC LIMIT 25"
    rows = db.query(sql, tuple(args))
    if not rows:
        return _msg(T["empty"])
    lines = [f"**{_name(r, lang)}**  ·  {r['price']:,} {_coin(lang)}".rstrip() for r in rows[:20]]
    embed = {"title": "🛒 " + T["title"], "description": "\n".join(lines)[:4000], "color": 0xD11A2A,
             "footer": {"text": config.SITE_URL}}
    menu = {"type": 3, "custom_id": "pick", "placeholder": T["pick"], "options": [
        {"label": _name(r, lang)[:100], "value": r["slug"], "description": f"{r['price']:,} {_coin(lang)}".rstrip()[:100]} for r in rows]}
    return _msg(embeds=[embed], components=[{"type": 1, "components": [menu]},
                                                              {"type": 1, "components": [{"type": 2, "style": 2, "label": T["buy"], "custom_id": "buylist"}]}],
                ephemeral=False)


def _buylist(lang):
    T = TXT[lang]
    rows = db.query("SELECT name_ar,name_en,note_ar,note_en,price FROM buylist WHERE active=1 "
                    "ORDER BY sort_order ASC, id ASC LIMIT 25")
    if not rows:
        return _msg(T["buy_empty"])
    lines = []
    for r in rows:
        note = (r["note_" + lang] or "").strip()
        lines.append(f"**{_name(r, lang)}**  ·  {r['price']:,} {_coin(lang)}".rstrip() + (f"\n> {note[:120]}" if note else ""))
    embed = {"title": "💰 " + T["buy_title"], "description": "\n".join(lines)[:4000], "color": 0xD11A2A,
             "footer": {"text": T["buy_how"]}}
    return _msg(embeds=[embed])


def _product(slug, lang):
    T = TXT[lang]
    p = db.one("SELECT * FROM products WHERE slug=? AND active=1", (slug,))
    if not p:
        return _msg(T["gone"])
    desc = (p["desc_" + lang] or p["desc_ar"] or p["desc_en"] or "")[:1500]
    embed = {"title": _name(p, lang), "description": desc, "color": 0xD11A2A, "fields": [
        {"name": T["price"], "value": f"{p['price']:,} {_coin(lang)}".rstrip(), "inline": True},
        {"name": "⭐", "value": (RARITY_AR.get(p["rarity"], p["rarity"]) if lang == "ar" else str(p["rarity"]).title()), "inline": True}]}
    img = p["image"] or ""
    if img.startswith("/"):
        embed["image"] = {"url": config.SITE_URL + img}
    buttons = [{"type": 2, "style": 4, "label": T["order"], "custom_id": "order:" + p["slug"]},
               {"type": 2, "style": 5, "label": T["site"], "url": f"{config.SITE_URL}/shop/{p['slug']}"}]
    return _msg(embeds=[embed], components=[{"type": 1, "components": buttons}])


def _modal(slug, lang):
    T = TXT[lang]
    row = lambda cid, label, style, req: {"type": 1, "components": [
        {"type": 4, "custom_id": cid, "label": label, "style": style, "required": req, "max_length": 60 if style == 1 else 400}]}
    return {"type": 9, "data": {"custom_id": "om:" + slug, "title": T["order"][:45],
                                "components": [row("ign", T["ign"], 1, True), row("note", T["note"], 2, False)]}}


def _submit(it, slug, lang):
    T = TXT[lang]
    vals = {}
    for r in it.get("data", {}).get("components", []):
        for c in r.get("components", []):
            vals[c.get("custom_id")] = c.get("value") or ""
    user = (it.get("member") or {}).get("user") or it.get("user") or {}
    uid = str(user.get("id", "0"))
    tag = (user.get("username") or "")[:50]
    try:
        o = cms.create_order("discord:" + uid, {"buyer": vals.get("ign", ""), "discord": tag, "note": vals.get("note", ""),
                                                "product": slug, "qty": 1, "lang": lang},
                            acct={"account_id": None, "username": "discord:" + (tag or uid)[:40]})
    except ApiError as e:
        return _msg(T["limit"] if e.status == 429 else (T["gone"] if e.status == 404 else T["err"]))
    return _msg(T["ok"].format(id=o["id"]))


def handle(it):
    kind = it.get("type")
    if kind == 1:
        return {"type": 1}
    lang = _lang(it)
    data = it.get("data") or {}
    if kind == 2 and data.get("name") in ("shop", "متجر"):
        opts = {o.get("name"): o.get("value") for o in data.get("options", []) if isinstance(o, dict)}
        return _shop(it, lang, opts.get("category"))
    if kind == 3:
        cid = str(data.get("custom_id", ""))
        if cid == "pick":
            vals = data.get("values") or []
            return _product(str(vals[0])[:60], lang) if vals else _msg(TXT[lang]["gone"])
        if cid == "buylist":
            return _buylist(lang)
        if cid.startswith("order:"):
            return _modal(cid[6:][:60], lang)
    if kind == 5 and str(data.get("custom_id", "")).startswith("om:"):
        return _submit(it, str(data["custom_id"])[3:][:60], lang)
    return _msg(TXT[lang]["err"])


def verify_request(req, raw):
    key = public_key()
    if not KEY_RE.match(key):
        raise ApiError(401, "invalid_signature")
    sig = req.header("X-Signature-Ed25519")
    ts = req.header("X-Signature-Timestamp")
    try:
        sigb = bytes.fromhex(sig)
    except ValueError:
        raise ApiError(401, "invalid_signature")
    if not ts or not ed25519_verify(bytes.fromhex(key), ts.encode() + raw, sigb):
        raise ApiError(401, "invalid_signature")


def interactions(req):
    if not security.limiter.hit("dcint:" + req.ip, 240, 60):
        raise ApiError(429, "too_many_requests")
    raw = req.body(64 * 1024)
    verify_request(req, raw)
    try:
        it = json.loads(raw.decode("utf-8"))
    except ValueError:
        raise ApiError(400, "invalid_json")
    return handle(it if isinstance(it, dict) else {})
