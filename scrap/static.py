"""Static file serving with ETag, gzip cache and safe path handling."""
import gzip
import hashlib
import mimetypes
import os
from pathlib import Path

TYPES = {
    ".css": "text/css; charset=utf-8", ".js": "text/javascript; charset=utf-8",
    ".mjs": "text/javascript; charset=utf-8", ".html": "text/html; charset=utf-8",
    ".svg": "image/svg+xml", ".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg",
    ".webp": "image/webp", ".gif": "image/gif", ".ico": "image/x-icon", ".json": "application/json",
    ".webmanifest": "application/manifest+json", ".txt": "text/plain; charset=utf-8",
    ".woff2": "font/woff2", ".mp3": "audio/mpeg", ".mp4": "video/mp4", ".webm": "video/webm",
}
COMPRESSIBLE = {".css", ".js", ".mjs", ".html", ".svg", ".json", ".webmanifest", ".txt"}
_gz_cache = {}


def _cache_control(ext, immutable):
    if immutable:
        return "public, max-age=2592000, immutable"
    if ext in (".css", ".js", ".mjs", ".html", ".mp3"):
        return "no-cache"
    return "public, max-age=604800"


def serve(root: Path, rel: str, req_headers, immutable=False):
    """Return (status, headers, body) for `rel` inside `root`, or None if not servable."""
    if "\x00" in rel or any(p.startswith(".") for p in rel.split("/") if p):
        return None
    try:
        root = root.resolve()
        path = (root / rel.lstrip("/")).resolve()
        path.relative_to(root)
    except (ValueError, OSError):
        return None
    ext = path.suffix.lower()
    if ext not in TYPES or not path.is_file():
        return None
    st = path.stat()
    etag = '"' + hashlib.md5(f"{st.st_mtime_ns}-{st.st_size}".encode()).hexdigest() + '"'
    headers = [("Content-Type", TYPES[ext]), ("ETag", etag),
               ("Cache-Control", _cache_control(ext, immutable)), ("X-Content-Type-Options", "nosniff")]
    if ext == ".svg":  # neutralise any script if the SVG is opened directly
        headers.append(("Content-Security-Policy", "default-src 'none'; style-src 'unsafe-inline'; sandbox"))
    if req_headers.get("If-None-Match") == etag:
        return 304, headers, b""
    if ext in (".mp3", ".mp4", ".webm"):  # audio/video need byte ranges (Safari, seeking, looping)
        return _serve_range(path, st.st_size, headers, req_headers.get("Range", ""))
    body = path.read_bytes()
    if ext in COMPRESSIBLE and len(body) > 600 and "gzip" in req_headers.get("Accept-Encoding", ""):
        key = (str(path), etag)
        gz = _gz_cache.get(key)
        if gz is None:
            if len(_gz_cache) > 300:
                _gz_cache.clear()
            gz = _gz_cache[key] = gzip.compress(body, 6, mtime=0)
        body = gz
        headers += [("Content-Encoding", "gzip"), ("Vary", "Accept-Encoding")]
    return 200, headers, body


def _serve_range(path, size, headers, rng):
    headers = headers + [("Accept-Ranges", "bytes")]
    if rng.startswith("bytes=") and "," not in rng:
        a, _, b = rng[6:].partition("-")
        try:
            start = int(a) if a else max(0, size - int(b))
            end = int(b) if (a and b) else size - 1
        except ValueError:
            return 416, [("Content-Range", f"bytes */{size}")], b""
        end = min(end, size - 1)
        if start > end or start >= size:
            return 416, [("Content-Range", f"bytes */{size}")], b""
        with open(path, "rb") as f:
            f.seek(start)
            data = f.read(end - start + 1)
        return 206, headers + [("Content-Range", f"bytes {start}-{end}/{size}")], data
    return 200, headers, path.read_bytes()
