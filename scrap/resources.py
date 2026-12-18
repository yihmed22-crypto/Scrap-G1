"""Schema-driven validation and CRUD for the admin-managed tables."""
import re
import time

from . import db


class ApiError(Exception):
    def __init__(self, status, code, message=None, **extra):
        super().__init__(code)
        self.status, self.code, self.message, self.extra = status, code, message or code, extra


SLUG_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
IMG_RE = re.compile(r"^/(uploads|assets)/[A-Za-z0-9_./-]+$")
URL_RE = re.compile(r"^https?://[^\s<>\"']+$", re.I)
COLOR_RE = re.compile(r"^#[0-9a-fA-F]{6}$")
RARITIES = ("common", "uncommon", "rare", "epic", "legendary")
ICONS = ("blade", "gun", "shield", "chip", "wheel", "mask", "skull", "bolt")


class F:
    """A field: kind + constraints."""

    def __init__(self, kind, required=False, max=200, default="", lo=0, hi=1_000_000,
                 choices=None, table=None):
        self.kind, self.required, self.max, self.default = kind, required, max, default
        self.lo, self.hi, self.choices, self.table = lo, hi, choices, table

    def clean(self, name, value):
        k = self.kind
        if k in ("text", "long", "slug", "url", "image", "color", "enum"):
            if value is None:
                value = ""
            if not isinstance(value, str):
                raise ApiError(400, "invalid_field", field=name)
            value = value.replace("\r\n", "\n").replace("\r", "\n")
            value = value.strip() if k != "long" else value.strip("\n ")
            if "\x00" in value:
                raise ApiError(400, "invalid_field", field=name)
            if k != "long" and "\n" in value:
                raise ApiError(400, "invalid_field", field=name)
            if self.required and not value:
                raise ApiError(400, "required_field", field=name)
            if len(value) > self.max:
                raise ApiError(400, "too_long", field=name)
            if not value:
                return ""
            if k == "slug" and not SLUG_RE.match(value):
                raise ApiError(400, "invalid_field", field=name)
            if k == "url" and not URL_RE.match(value):
                raise ApiError(400, "invalid_url", field=name)
            if k == "image" and (not IMG_RE.match(value) or ".." in value):
                raise ApiError(400, "invalid_image", field=name)
            if k == "color" and not COLOR_RE.match(value):
                raise ApiError(400, "invalid_field", field=name)
            if k == "enum" and value not in self.choices:
                raise ApiError(400, "invalid_field", field=name)
            return value
        if k == "int":
            if isinstance(value, bool) or value in (None, ""):
                if self.required:
                    raise ApiError(400, "required_field", field=name)
                return int(self.default or 0)
            try:
                v = int(value)
            except (TypeError, ValueError):
                raise ApiError(400, "invalid_field", field=name)
            if not self.lo <= v <= self.hi:
                raise ApiError(400, "out_of_range", field=name)
            return v
        if k == "bool":
            return 1 if value in (True, 1, "1", "true", "on") else 0
        if k == "fk":
            try:
                v = int(value)
            except (TypeError, ValueError):
                raise ApiError(400, "required_field", field=name)
            if not db.scalar(f"SELECT 1 FROM {self.table} WHERE id=?", (v,)):
                raise ApiError(400, "invalid_field", field=name)
            return v
        raise AssertionError(k)


def slugify(text: str) -> str:
    s = re.sub(r"[^a-z0-9]+", "-", (text or "").lower()).strip("-")
    return s[:60] or "item"


class Resource:
    def __init__(self, name, table, fields, order, searchable=(), auto_ts=("created_at",),
                 slug_from=None, delete_guard=None):
        self.name, self.table, self.fields, self.order = name, table, fields, order
        self.searchable, self.auto_ts, self.slug_from = searchable, auto_ts, slug_from
        self.delete_guard = delete_guard

    # --------------------------------------------------------------- helpers
    def _clean(self, data, partial=False):
        if not isinstance(data, dict):
            raise ApiError(400, "invalid_body")
        out = {}
        for name, f in self.fields.items():
            if name not in data:
                if partial:
                    continue
                if f.required and f.kind != "slug":
                    raise ApiError(400, "required_field", field=name)
                out[name] = f.default if f.kind not in ("bool", "int") else f.clean(name, f.default)
                continue
            out[name] = f.clean(name, data[name])
        return out

    def _unique_slug(self, base, exclude_id=None):
        slug, n = base, 2
        while db.scalar(f"SELECT 1 FROM {self.table} WHERE slug=? AND id<>?", (slug, exclude_id or 0)):
            slug = f"{base}-{n}"
            n += 1
        return slug

    # ------------------------------------------------------------------ CRUD
    def list(self, params):
        where, args = [], []
        q = (params.get("q") or "").strip()[:60]
        if q and self.searchable:
            like = "%" + q.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_") + "%"
            where.append("(" + " OR ".join(f"{c} LIKE ? ESCAPE '\\'" for c in self.searchable) + ")")
            args += [like] * len(self.searchable)
        for key in ("status", "category_id"):
            if params.get(key) and key in self.fields:
                where.append(f"{key}=?")
                args.append(params[key])
        sql = f"SELECT * FROM {self.table}"
        if where:
            sql += " WHERE " + " AND ".join(where)
        sql += f" ORDER BY {self.order}"
        return db.query(sql, args)

    def get(self, id_):
        row = db.one(f"SELECT * FROM {self.table} WHERE id=?", (id_,))
        if not row:
            raise ApiError(404, "not_found")
        return row

    def create(self, data):
        clean = self._clean(data)
        if "slug" in self.fields:
            base = clean.get("slug") or slugify(clean.get(self.slug_from, ""))
            clean["slug"] = self._unique_slug(base)
        now = int(time.time())
        for ts in self.auto_ts:
            clean[ts] = now
        cols = ", ".join(clean)
        marks = ", ".join("?" for _ in clean)
        try:
            id_ = db.execute(f"INSERT INTO {self.table}({cols}) VALUES({marks})", tuple(clean.values()))
        except Exception as e:  # unique violation etc.
            raise ApiError(409, "conflict", str(e))
        return self.get(id_)

    def update(self, id_, data):
        self.get(id_)
        clean = self._clean(data, partial=True)
        if "slug" in clean:
            base = clean["slug"] or slugify(data.get(self.slug_from, "") or "")
            clean["slug"] = self._unique_slug(base, id_)
        if "updated_at" in self.auto_ts or self._has_col("updated_at"):
            clean["updated_at"] = int(time.time())
        if clean:
            sets = ", ".join(f"{k}=?" for k in clean)
            try:
                db.execute(f"UPDATE {self.table} SET {sets} WHERE id=?", (*clean.values(), id_))
            except Exception as e:
                raise ApiError(409, "conflict", str(e))
        return self.get(id_)

    def _has_col(self, col):
        return any(r["name"] == col for r in db.query(f"PRAGMA table_info({self.table})"))

    def delete(self, id_):
        self.get(id_)
        if self.delete_guard:
            self.delete_guard(id_)
        db.execute(f"DELETE FROM {self.table} WHERE id=?", (id_,))


def _category_guard(id_):
    if db.scalar("SELECT COUNT(*) FROM products WHERE category_id=?", (id_,)):
        raise ApiError(409, "category_in_use")


NEWS = Resource(
    "news", "news",
    {
        "title_ar": F("text", True, 200), "title_en": F("text", True, 200),
        "summary_ar": F("long", max=400), "summary_en": F("long", max=400),
        "body_ar": F("long", max=20000), "body_en": F("long", max=20000),
        "image": F("image", max=300),
        "pinned": F("bool"), "published": F("bool", default=1),
    },
    "pinned DESC, created_at DESC", ("title_ar", "title_en"), ("created_at", "updated_at"),
)

MEMBERS = Resource(
    "members", "members",
    {
        "name": F("text", True, 60),
        "role_ar": F("text", max=80), "role_en": F("text", max=80),
        "bio_ar": F("long", max=600), "bio_en": F("long", max=600),
        "image": F("image", max=300), "social_url": F("url", max=300),
        "sort_order": F("int", lo=0, hi=9999), "active": F("bool", default=1),
    },
    "sort_order ASC, id ASC", ("name", "role_ar", "role_en"),
)

CATEGORIES = Resource(
    "categories", "categories",
    {
        "slug": F("slug", max=40),
        "name_ar": F("text", True, 60), "name_en": F("text", True, 60),
        "icon": F("enum", choices=ICONS, default="blade"),
        "sort_order": F("int", lo=0, hi=9999),
    },
    "sort_order ASC, id ASC", ("name_ar", "name_en", "slug"), (), "name_en", _category_guard,
)

_stat = lambda: F("int", lo=0, hi=100, default=50)
PRODUCTS = Resource(
    "products", "products",
    {
        "slug": F("slug", max=60),
        "category_id": F("fk", True, table="categories"),
        "name_ar": F("text", True, 100), "name_en": F("text", True, 100),
        "desc_ar": F("long", max=1500), "desc_en": F("long", max=1500),
        "price": F("int", True, lo=0, hi=100_000_000),
        "rarity": F("enum", choices=RARITIES, default="common"),
        "image": F("image", max=300),
        "stat_power": _stat(), "stat_speed": _stat(), "stat_range": _stat(), "stat_control": _stat(),
        "featured": F("bool"), "active": F("bool", default=1),
    },
    "created_at DESC, id DESC", ("name_ar", "name_en", "slug"), ("created_at",), "name_en",
)

APPLICATIONS = Resource(
    "applications", "applications",
    {"status": F("enum", choices=("new", "accepted", "rejected"), default="new")},
    "created_at DESC", ("gamertag", "discord"), (),
)

ALL = (NEWS, MEMBERS, CATEGORIES, PRODUCTS, APPLICATIONS)
BY_NAME = {r.name: r for r in ALL}
# Applications are created only through the public form; admins can only change status / delete.
READ_ONLY_CREATE = {"applications"}


# ------------------------------------------------------------------ settings
LANG, PLAIN = "lang", "plain"
# key -> (kind, field)   kind: lang|plain ; field validates each value
SETTINGS = {
    # texts (bilingual)
    "hero_kicker": (LANG, F("text", max=100)),
    "hero_title": (LANG, F("text", max=140)),
    "hero_subtitle": (LANG, F("long", max=500)),
    "site_tagline": (LANG, F("text", max=160)),
    "about_title": (LANG, F("text", max=120)),
    "about_text": (LANG, F("long", max=2000)),
    "about_text2": (LANG, F("long", max=2000)),
    "value1_title": (LANG, F("text", max=60)), "value1_text": (LANG, F("long", max=240)),
    "value2_title": (LANG, F("text", max=60)), "value2_text": (LANG, F("long", max=240)),
    "value3_title": (LANG, F("text", max=60)), "value3_text": (LANG, F("long", max=240)),
    "stat1_label": (LANG, F("text", max=40)), "stat2_label": (LANG, F("text", max=40)),
    "stat3_label": (LANG, F("text", max=40)),
    "gang_intro": (LANG, F("long", max=400)),
    "news_intro": (LANG, F("long", max=400)),
    "shop_intro": (LANG, F("long", max=400)),
    "join_title": (LANG, F("text", max=120)),
    "join_text": (LANG, F("long", max=600)),
    "footer_text": (LANG, F("long", max=300)),
    "seo_description": (LANG, F("long", max=300)),
    # plain values
    "stat1_value": (PLAIN, F("text", max=12)), "stat2_value": (PLAIN, F("text", max=12)),
    "stat3_value": (PLAIN, F("text", max=12)),
    "url_discord": (PLAIN, F("url", max=300)), "url_youtube": (PLAIN, F("url", max=300)),
    "url_x": (PLAIN, F("url", max=300)), "url_twitch": (PLAIN, F("url", max=300)),
    "hero_image": (PLAIN, F("image", max=300)), "page_bg_image": (PLAIN, F("image", max=300)),
    "logo_image": (PLAIN, F("image", max=300)), "og_image": (PLAIN, F("image", max=300)),
    "smoke_intensity": (PLAIN, F("int", lo=0, hi=100, default=60)),
    "glow_intensity": (PLAIN, F("int", lo=0, hi=100, default=60)),
    "accent_color": (PLAIN, F("color", max=7)),
}


def get_settings():
    out = {}
    for row in db.query("SELECT key, value_ar, value_en FROM settings"):
        if row["key"] in SETTINGS:
            out[row["key"]] = {"ar": row["value_ar"], "en": row["value_en"]}
    return out


def save_settings(data):
    if not isinstance(data, dict):
        raise ApiError(400, "invalid_body")
    with db.tx():
        for key, val in data.items():
            if key not in SETTINGS:
                raise ApiError(400, "invalid_field", field=key)
            kind, field = SETTINGS[key]
            if kind == LANG:
                if not isinstance(val, dict):
                    raise ApiError(400, "invalid_field", field=key)
                ar, en = field.clean(key, val.get("ar", "")), field.clean(key, val.get("en", ""))
            else:
                if isinstance(val, dict):
                    val = val.get("en", "")
                ar = en = str(field.clean(key, val))
            db.execute(
                "INSERT INTO settings(key,value_ar,value_en) VALUES(?,?,?) "
                "ON CONFLICT(key) DO UPDATE SET value_ar=excluded.value_ar, value_en=excluded.value_en",
                (key, ar, en),
            )
