"""Integration tests: boots a real server on a temp database and attacks/uses it over HTTP.
Run:  python3 -m unittest discover -s tests -v
"""
import http.client, json, os, re, shutil, subprocess, sys, tempfile, time, unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PORT = 8123
PW = "Test-Password-2026"
PNG = b"\x89PNG\r\n\x1a\n" + b"\0" * 64


class Client:
    def __init__(self):
        self.cookie = ""
        self.csrf = ""

    def req(self, method, path, body=None, headers=None, raw=None):
        c = http.client.HTTPConnection("127.0.0.1", PORT, timeout=10)
        h = {"Host": f"127.0.0.1:{PORT}"}
        if self.cookie: h["Cookie"] = self.cookie
        h.update(headers or {})
        data = raw
        if body is not None:
            data = json.dumps(body).encode(); h["Content-Type"] = "application/json"
        c.request(method, path, body=data, headers=h)
        r = c.getresponse(); payload = r.read()
        hd = {k.lower(): v for k, v in r.getheaders()}
        try: js = json.loads(payload)
        except Exception: js = None
        return r.status, hd, payload, js

    def login(self, user="admin", pw=PW):
        s, hd, _, js = self.req("POST", "/api/admin/login", {"username": user, "password": pw})
        if s == 200:
            self.cookie = hd["set-cookie"].split(";")[0]; self.csrf = js["csrf"]
        return s, hd, js

    def register(self, username, pw="Visitor-Pass-123", **extra):
        s, hd, _, js = self.req("POST", "/api/account/register", {"username": username, "password": pw, **extra})
        if s == 201:
            self.cookie = hd["set-cookie"].split(";")[0]; self.csrf = js["account"]["csrf"]
        return s, js

    def account_login(self, username, pw="Visitor-Pass-123"):
        s, hd, _, js = self.req("POST", "/api/account/login", {"username": username, "password": pw})
        if s == 200:
            self.cookie = hd["set-cookie"].split(";")[0]; self.csrf = js["account"]["csrf"]
        return s, js

    def admin(self, method, path, body=None, **kw):
        return self.req(method, path, body, {"X-CSRF-Token": self.csrf, **kw.pop("headers", {})}, **kw)


class Base(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.mkdtemp()
        env = dict(os.environ, SCRAP_DATA_DIR=cls.tmp, SCRAP_PORT=str(PORT), SCRAP_ADMIN_PASSWORD=PW,
                   SCRAP_SITE_URL="https://scrap.example", SCRAP_WEBHOOK_ALLOW_LOCAL="1", **getattr(cls, "extra_env", {}))
        cls.proc = subprocess.Popen([sys.executable, str(ROOT / "server.py")], env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        for _ in range(50):
            try: http.client.HTTPConnection("127.0.0.1", PORT, timeout=1).request("GET", "/"); break
            except OSError: time.sleep(.2)
        cls.admin_c = Client(); assert cls.admin_c.login()[0] == 200

    @classmethod
    def tearDownClass(cls):
        cls.proc.terminate(); cls.proc.wait(5); shutil.rmtree(cls.tmp, ignore_errors=True)


class TestPublic(Base):
    def test_default_language_is_arabic_rtl(self):
        _, _, body, _ = Client().req("GET", "/")
        html = body.decode(); self.assertIn('<html lang="ar" dir="rtl">', html)

    def test_english_via_query_and_cookie(self):
        _, _, body, _ = Client().req("GET", "/?lang=en"); self.assertIn('<html lang="en" dir="ltr">', body.decode())
        _, _, body, _ = Client().req("GET", "/shop", headers={"Cookie": "scrap_lang=en"}); self.assertIn('lang="en" dir="ltr"', body.decode())

    def test_seo_tags(self):
        html = Client().req("GET", "/")[2].decode()
        for needle in ('rel="canonical"', 'hreflang="ar"', 'hreflang="en"', 'og:title', 'application/ld+json', '"Organization"'):
            self.assertIn(needle, html)
        prod = Client().req("GET", "/shop/92fs?lang=en")[2].decode()
        self.assertIn('"@type":"Product"', prod); self.assertIn("92FS | SCRAP", prod)
        self.assertIn("https://scrap.example/shop/92fs", prod)

    def test_404_status_noindex(self):
        s, _, body, _ = Client().req("GET", "/does-not-exist"); self.assertEqual(s, 404); self.assertIn("noindex", body.decode())
        self.assertEqual(Client().req("GET", "/shop/nope")[0], 404); self.assertEqual(Client().req("GET", "/news/99999")[0], 404)

    def test_sitemap_robots(self):
        sm = Client().req("GET", "/sitemap.xml")[2].decode()
        self.assertIn("https://scrap.example/shop/92fs", sm); self.assertIn("hreflang", sm)
        rb = Client().req("GET", "/robots.txt")[2].decode(); self.assertIn("Disallow: /admin", rb); self.assertIn("Sitemap: https://scrap.example/sitemap.xml", rb)

    def test_security_headers_and_hsts(self):
        _, hd, _, _ = Client().req("GET", "/")
        self.assertIn("default-src 'self'", hd["content-security-policy"]); self.assertEqual(hd["x-frame-options"], "SAMEORIGIN")
        self.assertIn("strict-transport-security", hd)  # https SITE_URL enables HSTS

    def test_public_api_shapes(self):
        c = Client()
        n = c.req("GET", "/api/news?limit=2")[3]; self.assertEqual(len(n["items"]), 2); self.assertIn("title_ar", n["items"][0]); self.assertNotIn("body_ar", n["items"][0])
        p = c.req("GET", "/api/products?category=weapons&sort=price_desc")[3]; prices = [i["price"] for i in p["items"]]; self.assertEqual(prices, sorted(prices, reverse=True))
        self.assertEqual(c.req("GET", "/api/products?q=%25")[3]["total"], 0)  # LIKE wildcards are escaped
        s, hd, _, _ = c.req("GET", "/api/boot"); self.assertEqual(s, 200)
        s2, _, _, _ = c.req("GET", "/api/boot", headers={"If-None-Match": hd["etag"]}); self.assertEqual(s2, 304)

    def test_path_traversal(self):
        c = Client()
        for path in ("/assets/../server.py", "/assets/%2e%2e/server.py", "/uploads/../secret.key", "/uploads/%2e%2e/scrap.db", "/assets/art/../../../etc/passwd", "/admin/../server.py"):
            self.assertIn(c.req("GET", path)[0], (404, 400), path)

    def test_join_form_honeypot_and_rate_limit(self):
        c = Client(); H = {"Origin": f"http://127.0.0.1:{PORT}"}
        self.assertEqual(c.req("POST", "/api/join", {"gamertag": ""}, H)[0], 400)
        self.assertEqual(c.req("POST", "/api/join", {"gamertag": "Bot", "website": "http://spam"}, H)[0], 200)  # silently dropped
        self.assertEqual(c.req("POST", "/api/join", {"gamertag": "Real1"}, H)[0], 200)
        self.assertEqual(c.req("POST", "/api/join", {"gamertag": "Real2"}, H)[0], 200)
        self.assertEqual(c.req("POST", "/api/join", {"gamertag": "Real3"}, H)[0], 200)
        self.assertEqual(c.req("POST", "/api/join", {"gamertag": "Real4"}, H)[0], 429)
        apps = self.admin_c.admin("GET", "/api/admin/applications")[3]["items"]
        self.assertNotIn("Bot", [a["gamertag"] for a in apps]); self.assertIn("Real1", [a["gamertag"] for a in apps])

    def test_cross_site_post_blocked(self):
        s, _, _, js = Client().req("POST", "/api/join", {"gamertag": "Evil"}, {"Origin": "https://evil.example"})
        self.assertEqual((s, js["error"]), (403, "bad_origin"))


class TestAdminSecurity(Base):
    def test_admin_requires_login(self):
        c = Client()
        for m, p in (("GET", "/api/admin/news"), ("POST", "/api/admin/news"), ("GET", "/api/admin/users"), ("PUT", "/api/admin/settings"), ("POST", "/api/admin/media")):
            self.assertEqual(c.req(m, p, {} if m != "GET" else None)[0], 401, p)

    def test_cookie_flags(self):
        _, hd, _ = Client().login()
        sc = hd["set-cookie"]; self.assertIn("HttpOnly", sc); self.assertIn("SameSite=Strict", sc); self.assertIn("Path=/api/admin", sc); self.assertIn("Secure", sc)

    def test_csrf_enforced(self):
        a = self.admin_c; body = {"title_ar": "x", "title_en": "x"}
        self.assertEqual(a.req("POST", "/api/admin/news", body)[0], 403)  # cookie but no token
        self.assertEqual(a.req("POST", "/api/admin/news", body, {"X-CSRF-Token": "wrong"})[0], 403)
        self.assertEqual(a.admin("POST", "/api/admin/news", body, headers={"Origin": "https://evil.example"})[0], 403)
        s, _, _, js = a.admin("POST", "/api/admin/news", body); self.assertEqual(s, 201); a.admin("DELETE", f"/api/admin/news/{js['id']}")

    def test_lockout_after_failed_logins(self):
        a = Client(); a.login(); a.admin("POST", "/api/admin/users", {"username": "locktest", "password": "Lock-Password-1"})
        c = Client(); codes = [c.login("locktest", "bad-pass-1")[0] for _ in range(5)]
        self.assertEqual(codes, [401] * 5)
        self.assertEqual(c.login("locktest", "Lock-Password-1")[0], 429)  # locked even with the right password
        self.assertEqual(Client().login()[0], 200)  # other accounts are unaffected

    def test_validation_blocks_bad_input(self):
        a = self.admin_c; ok = {"title_ar": "ع", "title_en": "e"}
        for bad in ({"image": "/../../etc/passwd"}, {"image": "http://evil/x.png"}, {"image": "javascript:alert(1)"}):
            s, _, _, js = a.admin("POST", "/api/admin/news", {**ok, **bad}); self.assertEqual(s, 400, bad)
        s, _, _, _ = a.admin("POST", "/api/admin/members", {"name": "M", "social_url": "javascript:alert(1)"}); self.assertEqual(s, 400)
        s, _, _, _ = a.admin("POST", "/api/admin/products", {"name_ar": "a", "name_en": "b", "price": -5, "category_id": 1}); self.assertEqual(s, 400)
        s, _, _, _ = a.admin("POST", "/api/admin/products", {"name_ar": "a", "name_en": "b", "price": 5, "category_id": 9999}); self.assertEqual(s, 400)
        s, _, _, _ = a.admin("PUT", "/api/admin/settings", {"not_a_setting": "x"}); self.assertEqual(s, 400)
        s, _, _, _ = a.admin("DELETE", "/api/admin/categories/1"); self.assertEqual(s, 409)  # has products

    def test_xss_is_escaped_in_html_shell(self):
        a = self.admin_c
        a.admin("PUT", "/api/admin/settings", {"hero_title": {"ar": "</script><script>alert(1)</script>", "en": "<img src=x onerror=alert(1)>"}})
        nid = a.admin("POST", "/api/admin/news", {"title_ar": "<script>alert(1)</script>", "title_en": '"><svg onload=alert(1)>', "published": 1})[3]["id"]
        for path in ("/", f"/news/{nid}", f"/news/{nid}?lang=en"):
            html = Client().req("GET", path)[2].decode()
            self.assertNotIn("<script>alert", html); self.assertNotIn("<svg onload", html); self.assertNotIn("<img src=x", html)
            self.assertEqual(html.count("</script>"), html.count("<script"), path)  # boot JSON can't break out
        a.admin("DELETE", f"/api/admin/news/{nid}")

    def test_upload_validation(self):
        a = self.admin_c
        self.assertEqual(a.admin("POST", "/api/admin/media?name=a.png", raw=PNG)[0], 200)
        self.assertEqual(a.admin("POST", "/api/admin/media?name=a.svg", raw=b"<svg xmlns='http://www.w3.org/2000/svg'><script>alert(1)</script></svg>")[0], 415)
        self.assertEqual(a.admin("POST", "/api/admin/media?name=a.png", raw=b"MZ\x90\x00 not an image")[0], 415)
        self.assertEqual(a.admin("POST", "/api/admin/media?name=a.png", raw=b"")[0], 400)
        try:  # the server refuses oversized bodies up front and may drop the connection before we finish sending
            self.assertEqual(a.admin("POST", "/api/admin/media?name=big.png", raw=PNG + b"0" * (5 * 1024 * 1024))[0], 413)
        except (BrokenPipeError, ConnectionResetError):
            pass

    def test_password_policy_and_change(self):
        a = Client(); a.login()
        self.assertEqual(a.admin("POST", "/api/admin/password", {"current_password": PW, "new_password": "short1"})[3]["error"], "weak_password")
        self.assertEqual(a.admin("POST", "/api/admin/password", {"current_password": PW, "new_password": "onlyletterspassword"})[3]["error"], "weak_password")
        self.assertEqual(a.admin("POST", "/api/admin/password", {"current_password": "nope-nope-123", "new_password": "Another-Pass-77"})[3]["error"], "wrong_password")

    def test_new_admin_must_change_password(self):
        a = Client(); a.login()
        self.assertEqual(a.admin("POST", "/api/admin/users", {"username": "mod1", "password": "Mod-Password-1"})[0], 200)
        m = Client(); self.assertEqual(m.login("mod1", "Mod-Password-1")[0], 200)
        self.assertEqual(m.admin("GET", "/api/admin/news")[3]["error"], "password_change_required")
        self.assertEqual(m.admin("GET", "/api/admin/users")[0], 403)  # not an owner
        self.assertEqual(m.admin("POST", "/api/admin/password", {"current_password": "Mod-Password-1", "new_password": "Mod-Password-2"})[0], 200)
        self.assertEqual(m.admin("GET", "/api/admin/news")[0], 200)

    def test_logout_invalidates_session(self):
        c = Client(); c.login(); self.assertEqual(c.admin("GET", "/api/admin/me")[0], 200)
        c.admin("POST", "/api/admin/logout"); self.assertEqual(c.admin("GET", "/api/admin/me")[0], 401)


class TestAdminPasswordSetup(unittest.TestCase):
    """The first admin takes the operator's explicit password ("Op-Pass-123") and can sign in with it."""

    def run_py(self, code, tmp, **env):
        e = dict(os.environ, SCRAP_DATA_DIR=tmp, **env)
        return subprocess.run([sys.executable, "-c", code], cwd=ROOT, env=e, capture_output=True, text=True)

    def test_explicit_password_is_used_and_not_forced_to_change(self):
        tmp = tempfile.mkdtemp()
        try:
            r = self.run_py("from scrap import db, security; db.init(); security.bootstrap_admin(); "
                            "u = db.one('select * from users'); "
                            "print(u['username'], u['must_change'], security.verify_password('Op-Pass-123', u['password_hash']), security.verify_password('other', u['password_hash']))",
                            tmp, SCRAP_ADMIN_PASSWORD="Op-Pass-123")
            self.assertEqual(r.stdout.strip().splitlines()[-1], "admin 0 True False", r.stderr)
            self.assertFalse((Path(tmp) / "INITIAL_ADMIN_PASSWORD.txt").exists())
        finally:
            shutil.rmtree(tmp, ignore_errors=True)

    def test_no_password_generates_random_and_forces_change(self):
        tmp = tempfile.mkdtemp()
        try:
            env = {k: v for k, v in os.environ.items() if k != "SCRAP_ADMIN_PASSWORD"}
            r = subprocess.run([sys.executable, "-c", "from scrap import db, security; db.init(); security.bootstrap_admin(); print(db.one('select must_change m from users')['m'])"],
                               cwd=ROOT, env=dict(env, SCRAP_DATA_DIR=tmp), capture_output=True, text=True)
            self.assertEqual(r.stdout.strip().splitlines()[-1], "1", r.stderr)
            self.assertTrue((Path(tmp) / "INITIAL_ADMIN_PASSWORD.txt").exists())
        finally:
            shutil.rmtree(tmp, ignore_errors=True)

    def test_reset_tool(self):
        tmp = tempfile.mkdtemp()
        try:
            self.run_py("from scrap import db, security; db.init(); security.bootstrap_admin()", tmp, SCRAP_ADMIN_PASSWORD="first password")
            r = subprocess.run([sys.executable, str(ROOT / "tools" / "reset_admin_password.py"), "admin", "Op-Pass-123"],
                               env=dict(os.environ, SCRAP_DATA_DIR=tmp), capture_output=True, text=True)
            self.assertIn("updated", r.stdout, r.stderr)
            r = self.run_py("from scrap import db, security; u = db.one('select * from users'); print(security.verify_password('Op-Pass-123', u['password_hash']))", tmp)
            self.assertEqual(r.stdout.strip(), "True")
        finally:
            shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    unittest.main()
