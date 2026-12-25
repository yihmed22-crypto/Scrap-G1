"""Image uploads: validated by magic bytes, stored under random names."""
import os
import re
import secrets
import time

from . import config, db
from .resources import ApiError

# SVG is deliberately not accepted for uploads (script injection risk).
SIGNATURES = (
    (b"\x89PNG\r\n\x1a\n", "png", "image/png"),
    (b"\xff\xd8\xff", "jpg", "image/jpeg"),
    (b"GIF87a", "gif", "image/gif"),
    (b"GIF89a", "gif", "image/gif"),
)


def sniff(data: bytes):
    for sig, ext, mime in SIGNATURES:
        if data.startswith(sig):
            return ext, mime
    if data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return "webp", "image/webp"
    return None


def save_upload(data: bytes, original: str):
    if not data:
        raise ApiError(400, "empty_file")
    if len(data) > config.MAX_UPLOAD_BYTES:
        raise ApiError(413, "file_too_large")
    kind = sniff(data)
    if not kind:
        raise ApiError(415, "unsupported_image")
    ext, mime = kind
    config.UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    name = f"{secrets.token_hex(10)}.{ext}"
    path = config.UPLOAD_DIR / name
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o644)
    with os.fdopen(fd, "wb") as f:
        f.write(data)
    original = re.sub(r"[^\w.\- \u0600-\u06FF]", "", original or "")[:80]
    db.execute(
        "INSERT INTO media(filename,original,mime,size,created_at) VALUES(?,?,?,?,?)",
        (name, original, mime, len(data), int(time.time())),
    )
    return {"url": f"/uploads/{name}", "filename": name, "original": original, "mime": mime, "size": len(data)}


def sniff_video(data: bytes):
    if data[4:8] == b"ftyp":
        return "mp4", "video/mp4"
    if data[:4] == b"\x1a\x45\xdf\xa3":
        return "webm", "video/webm"
    return None


def save_video(data: bytes, original: str):
    if not data:
        raise ApiError(400, "empty_file")
    if len(data) > config.MAX_VIDEO_BYTES:
        raise ApiError(413, "video_too_large")
    kind = sniff_video(data)
    if not kind:
        raise ApiError(415, "unsupported_video")
    ext, mime = kind
    config.UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    name = f"{secrets.token_hex(10)}.{ext}"
    fd = os.open(config.UPLOAD_DIR / name, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o644)
    with os.fdopen(fd, "wb") as f:
        f.write(data)
    original = re.sub(r"[^\w.\- \u0600-\u06FF]", "", original or "")[:80]
    db.execute("INSERT INTO media(filename,original,mime,size,created_at) VALUES(?,?,?,?,?)",
               (name, original, mime, len(data), int(time.time())))
    return {"url": f"/uploads/{name}", "filename": name, "original": original, "mime": mime, "size": len(data)}


def bundled_art():
    d = config.PUBLIC_DIR / "assets" / "art"
    if not d.is_dir():
        return []
    return [{"url": f"/assets/art/{p.name}", "filename": p.name, "original": p.name,
             "mime": "image/svg+xml" if p.suffix == ".svg" else "image/png", "size": p.stat().st_size, "bundled": True}
            for p in sorted([*d.glob("*.svg"), *d.glob("*.png")]) if p.name != "og-default.png"]


def usages(url: str):
    """Where an image URL is referenced (used to protect against deleting live images)."""
    found = []
    for table, cols in (("news", ("image",)), ("members", ("image",)), ("products", ("image",)), ("pages", ("image",)), ("buylist", ("image",)), ("guarantees", ("image", "video_url"))):
        for col in cols:
            n = db.scalar(f"SELECT COUNT(*) FROM {table} WHERE {col}=?", (url,))
            if n:
                found.append(f"{table}:{n}")
    n = db.scalar("SELECT COUNT(*) FROM settings WHERE value_en=?", (url,)) + \
        db.scalar("SELECT COUNT(*) FROM settings_draft WHERE value_en=?", (url,))
    if n:
        found.append(f"settings:{n}")
    return found


def delete_media(media_id: int, force=False):
    row = db.one("SELECT * FROM media WHERE id=?", (media_id,))
    if not row:
        raise ApiError(404, "not_found")
    use = usages(f"/uploads/{row['filename']}")
    if use and not force:
        raise ApiError(409, "media_in_use", usages=use)
    db.execute("DELETE FROM media WHERE id=?", (media_id,))
    try:
        (config.UPLOAD_DIR / row["filename"]).unlink()
    except FileNotFoundError:
        pass
