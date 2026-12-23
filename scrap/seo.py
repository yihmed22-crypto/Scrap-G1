"""Server-rendered HTML shell (per-route meta tags, hreflang, JSON-LD), sitemap and robots."""
import html
import json
import re
import time
from datetime import datetime, timezone

from . import config, db, resources

STATIC_PAGES = {
    "/": {"ar": "عصابة ألعاب إلكترونية", "en": "Gaming Gang"},
    "/news": {"ar": "الأخبار والإعلانات", "en": "News & Announcements"},
    "/gang": {"ar": "أعضاء العصابة", "en": "The Crew"},
    "/shop": {"ar": "المتجر", "en": "Armory Shop"},
    "/sell": {"ar": "نشتري منكم", "en": "We Buy"},
    "/join": {"ar": "انضم إلينا", "en": "Join Us"},
    "/account": {"ar": "حسابي", "en": "My account"},
}
NOINDEX_PAGES = {"/account"}
NOT_FOUND = {"ar": "الصفحة غير موجودة", "en": "Page not found"}
DEFAULT_DESC = {
    "ar": "SCRAP عصابة ألعاب إلكترونية: أخبار، أعضاء، ومتجر لعناصر وأسلحة افتراضية خيالية.",
    "en": "SCRAP is a gaming gang: news, crew and a shop of fictional in-game items and weapons.",
}
NOSCRIPT = {
    "ar": "يتطلب موقع SCRAP تفعيل جافاسكربت لعرض المحتوى.",
    "en": "SCRAP needs JavaScript enabled to display its content.",
}
_TEMPLATE_CACHE = {}


def pick_lang(query: dict, cookies: dict) -> str:
    for cand in (query.get("lang"), cookies.get("scrap_lang")):
        if cand in config.LANGS:
            return cand
    return config.DEFAULT_LANG


def _template():
    path = config.PUBLIC_DIR / "index.html"
    mtime = path.stat().st_mtime
    hit = _TEMPLATE_CACHE.get("t")
    if not hit or hit[0] != mtime:
        _TEMPLATE_CACHE["t"] = (mtime, path.read_text(encoding="utf-8"))
    return _TEMPLATE_CACHE["t"][1]


def safe_json(obj) -> str:
    """JSON that is safe inside <script type=application/json>."""
    s = json.dumps(obj, ensure_ascii=False, separators=(",", ":"))
    return (s.replace("<", "\\u003c").replace(">", "\\u003e").replace("&", "\\u0026")
            .replace("\u2028", "\\u2028").replace("\u2029", "\\u2029"))


def _abs(url: str) -> str:
    if not url:
        return ""
    return url if url.startswith("http") else config.SITE_URL + url


def _setting(settings, key, lang):
    v = settings.get(key) or {}
    return v.get(lang) or v.get("en") or v.get("ar") or ""


def resolve(path: str):
    """Return (kind, data) for known routes or (None, None) for unknown ones."""
    path = path.rstrip("/") or "/"
    if path in STATIC_PAGES:
        return path, None
    m = re.fullmatch(r"/news/(\d+)", path)
    if m:
        row = db.one("SELECT * FROM news WHERE id=? AND published=1 AND publish_at<=?", (int(m.group(1)), int(time.time())))
        return ("news-item", row) if row else (None, None)
    m = re.fullmatch(r"/p/([a-z0-9-]{1,60})", path)
    if m:
        row = db.one("SELECT * FROM pages WHERE slug=? AND published=1", (m.group(1),))
        return ("page", row) if row else (None, None)
    m = re.fullmatch(r"/shop/([a-z0-9-]{1,60})", path)
    if m:
        row = db.one(
            "SELECT p.*, c.name_ar AS cat_ar, c.name_en AS cat_en FROM products p "
            "JOIN categories c ON c.id=p.category_id WHERE p.slug=? AND p.active=1", (m.group(1),))
        return ("product", row) if row else (None, None)
    return None, None


def _clip(text: str, n=160) -> str:
    text = re.sub(r"\s+", " ", text or "").strip()
    return text if len(text) <= n else text[: n - 1].rsplit(" ", 1)[0] + "…"


def render_shell(path: str, lang: str):
    """Build the HTML document for a route. Returns (status, html)."""
    kind, data = resolve(path)
    settings = resources.get_settings()
    brand = _setting(settings, "site_name", "en") or config.SITE_NAME
    site_desc = _setting(settings, "seo_description", lang) or DEFAULT_DESC[lang]
    og_image = _abs(_setting(settings, "og_image", "en")) or config.SITE_URL + "/assets/art/og-default.png"
    status, robots = 200, "index,follow,max-image-preview:large"
    jsonld = []
    clean_path = path.rstrip("/") or "/"

    if kind in STATIC_PAGES:
        page = STATIC_PAGES[kind][lang]
        if kind in NOINDEX_PAGES:
            robots = "noindex,nofollow"
        title = f"{brand} | {_setting(settings, 'site_tagline', lang) or page}" if kind == "/" else f"{page} | {brand}"
        desc = site_desc
        if kind == "/":
            same_as = [settings[k]["en"] for k in ("url_discord", "url_youtube", "url_x", "url_twitch")
                       if settings.get(k, {}).get("en")]
            jsonld.append({"@context": "https://schema.org", "@type": "Organization", "name": brand,
                           "url": config.SITE_URL, "logo": config.SITE_URL + "/assets/art/logo.svg",
                           "sameAs": same_as})
            jsonld.append({"@context": "https://schema.org", "@type": "WebSite", "name": brand,
                           "url": config.SITE_URL, "inLanguage": ["ar", "en"]})
    elif kind == "news-item":
        title = f"{data['title_' + lang] or data['title_en']} | {brand}"
        body = data["body_" + lang] or data["body_en"]
        desc = _clip(data["summary_" + lang] or body) or site_desc
        if data["image"]:
            og_image = _abs(data["image"])
        jsonld.append({
            "@context": "https://schema.org", "@type": "NewsArticle",
            "headline": data["title_" + lang] or data["title_en"], "image": [og_image],
            "datePublished": datetime.fromtimestamp(data["created_at"], timezone.utc).isoformat(),
            "dateModified": datetime.fromtimestamp(data["updated_at"], timezone.utc).isoformat(),
            "inLanguage": lang, "publisher": {"@type": "Organization", "name": brand},
        })
    elif kind == "page":
        title = f"{data['title_' + lang] or data['title_en']} | {brand}"
        desc = _clip(data["body_" + lang] or data["body_en"]) or site_desc
        if data["image"]:
            og_image = _abs(data["image"])
    elif kind == "product":
        name = data["name_" + lang] or data["name_en"]
        title = f"{name} | {brand}"
        desc = _clip(data["desc_" + lang] or data["desc_en"]) or site_desc
        if data["image"]:
            og_image = _abs(data["image"])
        jsonld.append({"@context": "https://schema.org", "@type": "Product", "name": name,
                       "description": desc, "image": [og_image], "category": data["cat_" + lang],
                       "brand": {"@type": "Brand", "name": brand}})
    else:
        status, robots = 404, "noindex"
        title, desc = f"{NOT_FOUND[lang]} | {brand}", site_desc

    other = "en" if lang == "ar" else "ar"
    url_ar = config.SITE_URL + (clean_path if clean_path != "/" else "/")
    url_en = url_ar + "?lang=en"
    canonical = url_en if lang == "en" else url_ar
    e = html.escape
    alternates = (
        f'<link rel="alternate" hreflang="ar" href="{e(url_ar)}">'
        f'<link rel="alternate" hreflang="en" href="{e(url_en)}">'
        f'<link rel="alternate" hreflang="x-default" href="{e(url_ar)}">'
    ) if status == 200 else ""
    og = (
        f'<meta property="og:type" content="{"article" if kind == "news-item" else "website"}">'
        f'<meta property="og:site_name" content="{brand}">'
        f'<meta property="og:title" content="{e(title)}">'
        f'<meta property="og:description" content="{e(desc)}">'
        f'<meta property="og:url" content="{e(canonical)}">'
        f'<meta property="og:image" content="{e(og_image)}">'
        f'<meta property="og:locale" content="{"ar_AR" if lang == "ar" else "en_US"}">'
        f'<meta property="og:locale:alternate" content="{"en_US" if lang == "ar" else "ar_AR"}">'
        f'<meta name="twitter:card" content="summary_large_image">'
        f'<meta name="twitter:title" content="{e(title)}">'
        f'<meta name="twitter:description" content="{e(desc)}">'
        f'<meta name="twitter:image" content="{e(og_image)}">'
    )
    ld = "".join(f'<script type="application/ld+json">{safe_json(j)}</script>' for j in jsonld)
    accent = _setting(settings, "accent_color", "en")
    accent = accent if resources.COLOR_RE.match(accent or "") else "#e10a22"
    boot = {"settings": settings, "categories": db.query(
        "SELECT id, slug, name_ar, name_en, icon FROM categories ORDER BY sort_order, id"),
        "menu_pages": db.query("SELECT slug,title_ar,title_en FROM pages WHERE published=1 AND in_menu=1 "
                               "ORDER BY sort_order, id")}

    out = _template()
    for key, val in {
        "{{LANG}}": lang, "{{DIR}}": "rtl" if lang == "ar" else "ltr", "{{OTHER}}": other,
        "{{TITLE}}": e(title), "{{DESC}}": e(desc), "{{CANON}}": e(canonical),
        "{{ROBOTS}}": robots, "{{ALTERNATES}}": alternates, "{{OG}}": og, "{{JSONLD}}": ld,
        "{{ACCENT}}": accent, "{{BOOT}}": safe_json(boot), "{{NOSCRIPT}}": e(NOSCRIPT[lang]),
    }.items():
        out = out.replace(key, val)
    return status, out


# ----------------------------------------------------------------- sitemap
def _iso(ts):
    return datetime.fromtimestamp(ts or time.time(), timezone.utc).strftime("%Y-%m-%d")


def sitemap_xml() -> str:
    entries = [(p, None) for p in STATIC_PAGES if p not in NOINDEX_PAGES]
    for r in db.query("SELECT slug, updated_at FROM pages WHERE published=1 ORDER BY id"):
        entries.append((f"/p/{r['slug']}", r["updated_at"]))
    for r in db.query("SELECT id, updated_at FROM news WHERE published=1 AND publish_at<=? ORDER BY id", (int(time.time()),)):
        entries.append((f"/news/{r['id']}", r["updated_at"]))
    for r in db.query("SELECT slug, created_at FROM products WHERE active=1 ORDER BY id"):
        entries.append((f"/shop/{r['slug']}", r["created_at"]))
    e = html.escape
    rows = []
    for path, ts in entries:
        u_ar = config.SITE_URL + path
        u_en = u_ar + "?lang=en"
        alt = (f'<xhtml:link rel="alternate" hreflang="ar" href="{e(u_ar)}"/>'
               f'<xhtml:link rel="alternate" hreflang="en" href="{e(u_en)}"/>'
               f'<xhtml:link rel="alternate" hreflang="x-default" href="{e(u_ar)}"/>')
        last = f"<lastmod>{_iso(ts)}</lastmod>" if ts else ""
        rows.append(f"<url><loc>{e(u_ar)}</loc>{last}{alt}</url>")
        rows.append(f"<url><loc>{e(u_en)}</loc>{last}{alt}</url>")
    return ('<?xml version="1.0" encoding="UTF-8"?>'
            '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" '
            'xmlns:xhtml="http://www.w3.org/1999/xhtml">' + "".join(rows) + "</urlset>")


def robots_txt() -> str:
    return (
        "User-agent: *\nAllow: /\nDisallow: /admin\nDisallow: /api/\n\n"
        f"Sitemap: {config.SITE_URL}/sitemap.xml\n"
    )
