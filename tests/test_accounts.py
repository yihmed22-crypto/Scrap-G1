"""Visitor accounts: registration, login, lockout, CSRF, sessions, admin management, security log."""
import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from test_api import Base, Client

PW = "Visitor-Pass-123"


class TestAccounts(Base):
    def test_01_register_validation_and_cookie(self):
        c = Client()
        for bad in ({"username": "ab"}, {"username": "has space"}, {"username": "ok_name", "password": "short1"},
                    {"username": "ok_name", "password": "onlyletters"}, {"username": "ok_name", "password": "12345678"},
                    {"username": "ok_name", "password": "password"}):
            self.assertEqual(c.req("POST", "/api/account/register", {"password": PW, **bad})[0], 400, bad)
        self.assertEqual(c.req("POST", "/api/account/register", {"username": "bot", "password": PW, "website": "x"})[0], 200)  # honeypot
        s, hd, _, js = c.req("POST", "/api/account/register", {"username": "Ali_G1", "password": PW, "display": "علي", "discord": "ali#1"})
        self.assertEqual(s, 201, js)
        ck = hd["set-cookie"]
        self.assertIn("HttpOnly", ck); self.assertIn("SameSite=Strict", ck); self.assertIn("Path=/", ck)
        self.assertNotIn(PW, str(js))
        self.assertEqual(Client().req("POST", "/api/account/register", {"username": "ali_g1", "password": PW})[0], 409)   # case-insensitive

    def test_02_me_and_session(self):
        self.assertIsNone(Client().req("GET", "/api/account/me")[3]["account"])
        c = Client(); self.assertEqual(c.account_login("Ali_G1")[0], 200)
        me = c.req("GET", "/api/account/me")[3]
        self.assertEqual(me["account"]["username"], "Ali_G1"); self.assertTrue(me["login_required"])
        # admin API is not reachable with a visitor cookie
        self.assertEqual(c.req("GET", "/api/admin/accounts")[0], 401)
        self.assertEqual(c.req("GET", "/api/admin/me")[0], 401)

    def test_03_csrf_and_origin(self):
        c = Client(); c.account_login("Ali_G1")
        self.assertEqual(c.req("PUT", "/api/account/profile", {"display": "x"})[0], 403)                     # no token
        self.assertEqual(c.req("PUT", "/api/account/profile", {"display": "x"}, {"X-CSRF-Token": "bad"})[0], 403)
        self.assertEqual(c.admin("PUT", "/api/account/profile", {"display": "x"}, headers={"Origin": "https://evil.example"})[0], 403)
        s, _, _, js = c.admin("PUT", "/api/account/profile", {"display": "علي الجديد", "discord": "ali#2"})
        self.assertEqual(s, 200, js); self.assertEqual(js["account"]["display"], "علي الجديد")
        self.assertEqual(Client().req("PUT", "/api/account/profile", {"display": "x"})[0], 401)

    def test_04_password_change_kills_other_sessions(self):
        a, b = Client(), Client(); a.account_login("Ali_G1"); b.account_login("Ali_G1")
        self.assertEqual(a.admin("PUT", "/api/account/password", {"current": "wrong", "password": "New-Pass-456"})[0], 401)
        self.assertEqual(a.admin("PUT", "/api/account/password", {"current": PW, "password": "weak"})[0], 400)
        self.assertEqual(a.admin("PUT", "/api/account/password", {"current": PW, "password": "New-Pass-456"})[0], 200)
        self.assertIsNotNone(a.req("GET", "/api/account/me")[3]["account"])           # this session survives
        self.assertIsNone(b.req("GET", "/api/account/me")[3]["account"])              # the other one is gone
        self.assertEqual(Client().account_login("Ali_G1", PW)[0], 401)
        self.assertEqual(Client().account_login("Ali_G1", "New-Pass-456")[0], 200)
        self.assertEqual(a.admin("PUT", "/api/account/password", {"current": "New-Pass-456", "password": PW})[0], 200)

    def test_05_lockout_and_generic_errors(self):
        self.assertEqual(Client().register("lock_me")[0], 201)
        a = self.admin_c
        e1 = Client().account_login("lock_me", "wrong-pass-1")
        e2 = Client().account_login("nobody_here", "wrong-pass-1")
        self.assertEqual((e1[0], e1[1]["error"]), (e2[0], e2[1]["error"]))           # same answer: no user enumeration
        codes = [Client().account_login("lock_me", "wrong-pass-%d" % i)[0] for i in range(6)]
        self.assertIn(429, codes)
        self.assertEqual(Client().account_login("lock_me")[0], 429)                  # even the right password is refused while locked
        lid = [x for x in a.admin("GET", "/api/admin/accounts?q=lock_me")[3]["items"]][0]["id"]
        self.assertEqual(a.admin("PUT", f"/api/admin/accounts/{lid}", {"unlock": True})[0], 200)
        self.assertEqual(Client().account_login("lock_me")[0], 200)

    def test_06_orders_need_login_and_are_linked(self):
        a = self.admin_c
        prod = Client().req("GET", "/api/products?limit=1")[3]["items"][0]
        self.assertEqual(Client().req("POST", "/api/orders", {"buyer": "Anon", "product": prod["slug"]})[0], 401)
        c = Client(); c.account_login("Ali_G1")
        s, _, _, o = c.admin("POST", "/api/orders", {"buyer": "Ali", "product": prod["slug"], "qty": 1}); self.assertEqual(s, 200, o)
        mine = c.req("GET", "/api/account/mine")[3]
        self.assertEqual(len(mine["orders"]), 1); self.assertEqual(Client().req("GET", "/api/account/mine")[0], 401)
        lst = a.admin("GET", "/api/admin/orders")[3]["items"]
        self.assertEqual([x["account_name"] for x in lst if x["id"] == o["id"]], ["Ali_G1"])
        # switch the requirement off: anonymous orders work again
        a.admin("PUT", "/api/admin/settings", {"login_required": "0"}); a.admin("POST", "/api/admin/publish")
        self.assertEqual(Client().req("POST", "/api/orders", {"buyer": "Anon", "product": prod["slug"]})[0], 200)
        a.admin("PUT", "/api/admin/settings", {"login_required": "1"}); a.admin("POST", "/api/admin/publish")
        self.assertEqual(Client().req("POST", "/api/orders", {"buyer": "Anon", "product": prod["slug"]})[0], 401)

    def test_07_admin_manage_accounts(self):
        a = self.admin_c
        self.assertEqual(Client().req("GET", "/api/admin/accounts")[0], 401)
        items = a.admin("GET", "/api/admin/accounts")[3]["items"]
        self.assertNotIn("password", str(items)); self.assertTrue(any(x["username"] == "Ali_G1" and x["orders"] == 1 for x in items))
        aid = [x for x in items if x["username"] == "Ali_G1"][0]["id"]
        live = Client(); live.account_login("Ali_G1")
        self.assertTrue([x for x in a.admin("GET", "/api/admin/accounts")[3]["items"] if x["id"] == aid][0]["online"])
        self.assertGreaterEqual(a.admin("GET", "/api/admin/stats")[3]["accounts_online"], 1)
        d = a.admin("GET", f"/api/admin/accounts/{aid}")[3]
        self.assertEqual(len(d["orders"]), 1); self.assertTrue(d["logins"])
        # disable: live session dies at once, login says disabled only after the right password
        self.assertEqual(a.admin("PUT", f"/api/admin/accounts/{aid}", {"status": "disabled"})[0], 200)
        self.assertIsNone(live.req("GET", "/api/account/me")[3]["account"])
        self.assertEqual(Client().account_login("Ali_G1", "wrong-pass-9")[1]["error"], "invalid_credentials")
        self.assertEqual(Client().account_login("Ali_G1")[1]["error"], "account_disabled")
        self.assertEqual(a.admin("PUT", f"/api/admin/accounts/{aid}", {"status": "bogus"})[0], 400)
        self.assertEqual(a.admin("PUT", f"/api/admin/accounts/{aid}", {"status": "active", "admin_note": "ثقة"})[0], 200)
        # reset password: temporary one works, old one does not
        tmp = a.admin("POST", f"/api/admin/accounts/{aid}/password")[3]["password"]
        self.assertEqual(Client().account_login("Ali_G1")[0], 401)
        self.assertEqual(Client().account_login("Ali_G1", tmp)[0], 200)
        # delete: account gone, its order kept
        self.assertEqual(a.admin("DELETE", f"/api/admin/accounts/{aid}")[0], 200)
        self.assertEqual(Client().account_login("Ali_G1", tmp)[0], 401)
        self.assertTrue(any(x["buyer"] == "Ali" for x in a.admin("GET", "/api/admin/orders")[3]["items"]))

    def test_08_security_log(self):
        a = self.admin_c
        Client().login("admin", "wrong-admin-pass-1")
        log = a.admin("GET", "/api/admin/security-log")[3]["items"]
        self.assertTrue(any(x["kind"] == "admin" and not x["ok"] and x["reason"] == "bad_credentials" for x in log))
        self.assertTrue(any(x["kind"] == "account" and x["reason"] in ("locked", "bad_credentials") for x in log))
        self.assertTrue(any(x["kind"] == "account" and x["ok"] and x["reason"] == "register" for x in log))
        only_fail = a.admin("GET", "/api/admin/security-log?ok=0")[3]["items"]
        self.assertTrue(only_fail and all(not x["ok"] for x in only_fail))
        self.assertGreater(a.admin("GET", "/api/admin/stats")[3]["failed_logins_24h"], 0)
        self.assertEqual(Client().req("GET", "/api/admin/security-log")[0], 401)
        # backup carries accounts but never sessions
        import io, json, zipfile
        raw = a.admin("GET", "/api/admin/backup")[2]
        tables = json.loads(zipfile.ZipFile(io.BytesIO(raw)).read("data.json"))["tables"]
        self.assertIn("accounts", tables); self.assertNotIn("account_sessions", tables)


if __name__ == "__main__":
    unittest.main()
