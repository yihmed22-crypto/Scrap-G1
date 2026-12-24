#!/usr/bin/env python3
"""SCRAP web server (WSGI).

Development:   python server.py
Production:    gunicorn -w 2 -b 127.0.0.1:8000 server:application   (behind Nginx, see deploy/)
"""
import gzip
import sys
import traceback
from http import HTTPStatus
from socketserver import ThreadingMixIn
from wsgiref.simple_server import WSGIRequestHandler, WSGIServer, make_server

from scrap import api, config, db, security, seo, static
from scrap.resources import ApiError

CSP = ("default-src 'self'; script-src 'self' https://challenges.cloudflare.com; style-src 'self' 'unsafe-inline' https://fonts.googleapis.com; "
       "font-src 'self' https://fonts.gstatic.com; img-src 'self' data: blob:; connect-src 'self'; frame-src 'self' https://challenges.cloudflare.com https://www.youtube-nocookie.com https://player.vimeo.com; media-src 'self'; "
       "object-src 'none'; base-uri 'self'; form-action 'self'; frame-ancestors 'self'")
SECURITY_HEADERS = [
    ("Content-Security-Policy", CSP),
    ("X-Content-Type-Options", "nosniff"),
    ("X-Frame-Options", "SAMEORIGIN"),
    ("Referrer-Policy", "strict-origin-when-cross-origin"),
    ("Permissions-Policy", "camera=(), microphone=(), geolocation=(), payment=()"),
    ("Cross-Origin-Opener-Policy", "same-origin"),
]


def startup():
    db.init()
    security.bootstrap_admin()
    from scrap import cms
    cms.ensure_roles()
    from scrap import seed
    seed.seed_if_empty()


def html_response(status, text, extra=None):
    return status, [("Content-Type", "text/html; charset=utf-8"), ("Cache-Control", "no-cache"),
                    ("Vary", "Cookie")] + (extra or []), text.encode("utf-8")


def route_request(req):
    path, method = req.path, req.method
    if path.startswith("/api/"):
        status, headers, body = api.dispatch(req)
        headers += [("X-Robots-Tag", "noindex")]
        if path.startswith("/api/admin"):
            headers.append(("Cache-Control", "no-store"))
        return status, headers, body

    if method not in ("GET", "HEAD"):
        return 405, [("Allow", "GET, HEAD"), ("Content-Type", "text/plain")], b"Method Not Allowed"

    hdrs = {"If-None-Match": req.header("If-None-Match"), "Accept-Encoding": req.header("Accept-Encoding"), "Range": req.header("Range")}

    if path.startswith("/assets/"):
        res = static.serve(config.PUBLIC_DIR, path, hdrs)
        return res or (404, [("Content-Type", "text/plain")], b"Not found")
    if path.startswith("/uploads/"):
        res = static.serve(config.UPLOAD_DIR, path[len("/uploads/"):], hdrs, immutable=True)
        return res or (404, [("Content-Type", "text/plain")], b"Not found")

    if path in ("/admin", "/admin/"):
        res = static.serve(config.PUBLIC_DIR, "/admin/index.html", hdrs)
        status, h, body = res
        return status, h + [("X-Robots-Tag", "noindex, nofollow")], body
    if path.startswith("/admin/"):
        res = static.serve(config.PUBLIC_DIR, path, hdrs)
        if not res:
            return 404, [("Content-Type", "text/plain")], b"Not found"
        return res[0], res[1] + [("X-Robots-Tag", "noindex, nofollow")], res[2]

    if path == "/robots.txt":
        return 200, [("Content-Type", "text/plain; charset=utf-8"), ("Cache-Control", "no-cache")], \
            seo.robots_txt().encode()
    if path == "/sitemap.xml":
        return 200, [("Content-Type", "application/xml; charset=utf-8"), ("Cache-Control", "no-cache")], \
            seo.sitemap_xml().encode()
    if path in ("/favicon.ico", "/favicon.svg"):
        res = static.serve(config.PUBLIC_DIR, "/assets/art/favicon.svg", hdrs)
        return res or (404, [("Content-Type", "text/plain")], b"Not found")

    # Everything else is the single-page app shell with per-route meta tags.
    lang = seo.pick_lang(req.query, req.cookies)
    status, page = seo.render_shell(path, lang)
    return html_response(status, page)


def application(environ, start_response):
    req = api.Request(environ)
    try:
        status, headers, body = route_request(req)
    except ApiError as e:
        status, headers, body = api.respond({"error": e.code, "message": e.message}, e.status)
    except Exception:
        traceback.print_exc(file=sys.stderr)
        status, headers, body = api.respond({"error": "server_error"}, 500)

    names = {k.lower() for k, _ in headers}
    for k, v in SECURITY_HEADERS:
        if k.lower() not in names:
            headers.append((k, v))
    if config.SECURE_COOKIES:
        headers.append(("Strict-Transport-Security", "max-age=31536000; includeSubDomains"))

    ctype = next((v for k, v in headers if k.lower() == "content-type"), "")
    if (status == 200 and len(body) > 600 and "content-encoding" not in names
            and "gzip" in req.header("Accept-Encoding")
            and ctype.split(";")[0] in ("text/html", "application/json", "application/xml", "text/plain")):
        body = gzip.compress(body, 5, mtime=0)
        headers += [("Content-Encoding", "gzip"), ("Vary", "Accept-Encoding")]

    headers = [(k, v) for k, v in headers if k.lower() != "content-length"]
    headers.append(("Content-Length", str(len(body))))
    if req.method == "HEAD":
        body = b""
    start_response(f"{status} {HTTPStatus(status).phrase}", headers)
    return [body]


class ThreadedServer(ThreadingMixIn, WSGIServer):
    daemon_threads = True


class QuietHandler(WSGIRequestHandler):
    def log_message(self, fmt, *args):
        sys.stderr.write("[%s] %s\n" % (self.log_date_time_string(), fmt % args))


startup()

if __name__ == "__main__":
    with make_server(config.HOST, config.PORT, application, ThreadedServer, QuietHandler) as httpd:
        print(f"[SCRAP] http://{config.HOST}:{config.PORT}  (Ctrl+C to stop)")
        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            pass
