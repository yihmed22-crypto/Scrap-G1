"""CMS tests: roles, audit/undo, draft/publish, pages, orders, discord, visits, backup/restore."""
import http.server, io, json, os, threading, time, unittest, zipfile
from test_api import Base, Client, PNG, PORT, PW


def mk_user(owner, name, role_id=None):
    s, _, _, js = owner.admin("POST", "/api/admin/users", {"username": name, "password": "Staff-Pass-2026", "role_id": role_id})
    assert s == 200, (s, js)
    c = Client(); assert c.login(name, "Staff-Pass-2026")[0] == 200
    # first login forces a password change
    c.admin("POST", "/api/admin/password", {"current_password": "Staff-Pass-2026", "new_password": "Staff-Pass-2027"})
    c2 = Client(); assert c2.login(name, "Staff-Pass-2027")[0] == 200
    return c2


class TestCMS(Base):
    def test_01_roles_and_permissions(self):
        a = self.admin_c
        s, _, _, js = a.admin("GET", "/api/admin/roles"); self.assertEqual(s, 200)
        names = {r["name_en"]: r for r in js["items"]}
        self.assertIn("Support", names)
        s, _, _, r = a.admin("POST", "/api/admin/roles", {"name_ar": "رتبة", "name_en": "NewsOnly", "permissions": ["news"]})
        self.assertEqual(s, 201)
        s, _, _, _ = a.admin("POST", "/api/admin/roles", {"name_ar": "x", "name_en": "x", "permissions": ["bogus"]}); self.assertEqual(s, 400)
        c = mk_user(a, "newsguy", r["id"])
        self.assertEqual(c.admin("GET", "/api/admin/news")[0], 200)
        self.assertEqual(c.admin("GET", "/api/admin/products")[0], 403)
        self.assertEqual(c.admin("GET", "/api/admin/orders")[0], 403)
        self.assertEqual(c.admin("PUT", "/api/admin/settings", {"hero_title": {"ar": "a", "en": "b"}})[0], 403)
        self.assertEqual(c.admin("POST", "/api/admin/publish")[0], 403)
        self.assertEqual(c.admin("GET", "/api/admin/backup")[0], 403)
        self.assertEqual(c.admin("GET", "/api/admin/roles")[0], 403)
        self.assertEqual(c.admin("GET", "/api/admin/audit")[0], 403)
        _, _, _, me = c.admin("GET", "/api/admin/me"); self.assertEqual(me["perms"], ["news"])
        # role in use cannot be deleted; changing perms applies immediately
        self.assertEqual(a.admin("DELETE", f"/api/admin/roles/{r['id']}")[0], 409)
        a.admin("PUT", f"/api/admin/roles/{r['id']}", {"name_ar": "رتبة", "name_en": "NewsOnly", "permissions": ["news", "products"]})
        self.assertEqual(c.admin("GET", "/api/admin/products")[0], 200)
        # assign another role to the user
        users = a.admin("GET", "/api/admin/users")[3]["items"]
        uid = [u for u in users if u["username"] == "newsguy"][0]["id"]
        self.assertEqual(a.admin("PUT", f"/api/admin/users/{uid}", {"role_id": names["Support"]["id"]})[0], 200)

    def test_02_draft_publish_undo(self):
        a = self.admin_c
        pub = lambda: Client().req("GET", "/api/boot")[3]["settings"]
        before = pub().get("hero_title", {}).get("en")
        s, _, _, js = a.admin("PUT", "/api/admin/settings", {"hero_title": {"ar": "عنوان جديد", "en": "Draft Title"}})
        self.assertEqual(s, 200); self.assertIn("hero_title", js["pending"])
        self.assertEqual(pub()["hero_title"]["en"], before)            # not live yet
        _, _, _, pv = a.admin("GET", "/api/admin/preview-boot")
        self.assertEqual(pv["settings"]["hero_title"]["en"], "Draft Title")  # preview shows draft
        s, _, _, js = a.admin("POST", "/api/admin/publish"); self.assertEqual(s, 200)
        self.assertEqual(pub()["hero_title"]["en"], "Draft Title")      # live now
        self.assertEqual(js["pending"], [])
        # discard path
        a.admin("PUT", "/api/admin/settings", {"hero_title": {"ar": "x", "en": "Discard me"}})
        a.admin("POST", "/api/admin/discard")
        self.assertEqual(pub()["hero_title"]["en"], "Draft Title")
        self.assertEqual(a.admin("GET", "/api/admin/settings")[3]["pending"], [])
        # undo the publish
        log = a.admin("GET", "/api/admin/audit")[3]["items"]
        pubs = [x for x in log if x["action"] == "publish"]; self.assertTrue(pubs[0]["undoable"])
        self.assertEqual(a.admin("POST", f"/api/admin/audit/{pubs[0]['id']}/undo")[0], 200)
        self.assertEqual(pub().get("hero_title", {}).get("en"), before)
        self.assertEqual(a.admin("POST", f"/api/admin/audit/{pubs[0]['id']}/undo")[0], 409)  # only once
        # validation of layout settings
        self.assertEqual(a.admin("PUT", "/api/admin/settings", {"home_sections": "evil:1"})[0], 400)
        s, _, _, js = a.admin("PUT", "/api/admin/settings", {"home_sections": "shop:1,hero:0", "font_en": "mono", "bg_color": "#101010"})
        self.assertEqual(s, 200)
        self.assertEqual(js["settings"]["home_sections"]["en"].split(",")[:2], ["shop:1", "hero:0"])
        self.assertEqual(a.admin("PUT", "/api/admin/settings", {"font_en": "comic"})[0], 400)
        a.admin("POST", "/api/admin/discard")

    def test_03_audit_undo_resources(self):
        a = self.admin_c
        s, _, _, n = a.admin("POST", "/api/admin/news", {"title_ar": "ت", "title_en": "Undo me", "body_en": "b"})
        self.assertEqual(s, 201)
        a.admin("PUT", f"/api/admin/news/{n['id']}", {"title_en": "Changed"})
        a.admin("DELETE", f"/api/admin/news/{n['id']}")
        log = a.admin("GET", "/api/admin/audit?entity=news")[3]["items"]
        acts = [x["action"] for x in log[:3]]; self.assertEqual(acts, ["delete", "update", "create"])
        self.assertEqual(a.admin("POST", f"/api/admin/audit/{log[0]['id']}/undo")[0], 200)   # restores
        self.assertEqual(a.admin("GET", f"/api/admin/news/{n['id']}")[3]["title_en"], "Changed")
        self.assertEqual(a.admin("POST", f"/api/admin/audit/{log[1]['id']}/undo")[0], 200)   # revert edit
        self.assertEqual(a.admin("GET", f"/api/admin/news/{n['id']}")[3]["title_en"], "Undo me")
        self.assertEqual(a.admin("POST", f"/api/admin/audit/{log[2]['id']}/undo")[0], 200)   # undo create
        self.assertEqual(a.admin("GET", f"/api/admin/news/{n['id']}")[0], 404)

    def test_04_news_publish_date(self):
        a = self.admin_c
        s, _, _, n = a.admin("POST", "/api/admin/news", {"title_ar": "مجدول", "title_en": "Scheduled", "publish_at": int(time.time()) + 86400})
        self.assertEqual(s, 201)
        self.assertEqual(Client().req("GET", f"/api/news/{n['id']}")[0], 404)
        a.admin("PUT", f"/api/admin/news/{n['id']}", {"publish_at": int(time.time()) - 5})
        self.assertEqual(Client().req("GET", f"/api/news/{n['id']}")[0], 200)

    def test_05_pages(self):
        a = self.admin_c
        s, _, _, p = a.admin("POST", "/api/admin/pages", {"title_ar": "القواعد", "title_en": "Rules", "body_en": "One\n\nTwo", "in_menu": True,
                                                         "video_url": "https://www.youtube.com/watch?v=abc123"})
        self.assertEqual(s, 201, p); self.assertEqual(p["slug"], "rules")
        self.assertEqual(a.admin("POST", "/api/admin/pages", {"title_ar": "x", "title_en": "x", "slug": "admin"})[0], 400)
        self.assertEqual(a.admin("POST", "/api/admin/pages", {"title_ar": "x", "title_en": "x", "video_url": "javascript:alert(1)"})[0], 400)
        c = Client()
        self.assertEqual(c.req("GET", "/api/pages/rules")[3]["title_en"], "Rules")
        self.assertIn("rules", [m["slug"] for m in c.req("GET", "/api/boot")[3]["menu_pages"]])
        st, _, body, _ = c.req("GET", "/p/rules?lang=en"); self.assertEqual(st, 200); self.assertIn(b"<title>Rules | SCRAP", body)
        self.assertIn(b"/p/rules", c.req("GET", "/sitemap.xml")[2])
        a.admin("PUT", f"/api/admin/pages/{p['id']}", {"published": False})
        self.assertEqual(c.req("GET", "/api/pages/rules")[0], 404)
        self.assertEqual(c.req("GET", "/p/rules")[0], 404)
        self.assertEqual(a.admin("DELETE", f"/api/admin/pages/{p['id']}")[0], 200)

    def test_06_orders_and_discord(self):
        a = self.admin_c
        prod = Client().req("GET", "/api/products?limit=1")[3]["items"][0]
        c = Client()
        self.assertEqual(c.req("POST", "/api/orders", {"buyer": "Zed", "product": prod["slug"]})[0], 401)   # login required
        self.assertEqual(c.register("zed_buyer")[0], 201)
        c.admin = c.admin                                                                                       # (csrf-carrying helper)
        order = lambda body: c.admin("POST", "/api/orders", body)
        self.assertEqual(order({"buyer": "Z", "product": prod["slug"]})[0], 400)
        self.assertEqual(order({"buyer": "Zed", "product": "nope"})[0], 404)
        self.assertEqual(order({"buyer": "Zed", "product": prod["slug"], "qty": 500})[0], 400)
        # local mock webhook receives the notification
        got = []
        class H(http.server.BaseHTTPRequestHandler):
            def do_POST(self):
                got.append(json.loads(self.rfile.read(int(self.headers["Content-Length"])))); self.send_response(204); self.end_headers()
            def log_message(self, *a): pass
        srv = http.server.HTTPServer(("127.0.0.1", 0), H); threading.Thread(target=srv.serve_forever, daemon=True).start()
        hook = f"http://127.0.0.1:{srv.server_port}/hook"
        # real validation: only discord.com webhooks are accepted
        self.assertEqual(a.admin("PUT", "/api/admin/discord", {"discord_webhook": "https://evil.example/x"})[0], 400)
        s, _, _, d = a.admin("PUT", "/api/admin/discord", {"discord_ticket_channel": "tickets", "discord_mention": "123456789"})
        self.assertEqual(s, 200); self.assertFalse(d["webhook_set"]); self.assertNotIn("discord_webhook", d)
        s, _, _, d = a.admin("PUT", "/api/admin/discord", {"discord_webhook": hook})
        self.assertTrue(d["webhook_set"]); self.assertNotIn(hook, json.dumps(d))   # secret never echoed back
        s, _, _, o = order({"buyer": "Zed", "discord": "zed#1", "product": prod["slug"], "qty": 2, "lang": "en", "note": "asap"})
        self.assertEqual(s, 200)
        orders = a.admin("GET", "/api/admin/orders")[3]["items"]
        self.assertEqual(orders[0]["qty"], 2); self.assertEqual(orders[0]["price"], prod["price"]); self.assertEqual(orders[0]["status"], "new")
        s, _, _, _ = a.admin("PUT", f"/api/admin/orders/{orders[0]['id']}", {"status": "done", "ticket_url": "https://discord.com/channels/1/2", "admin_note": "ok"})
        self.assertEqual(s, 200)
        self.assertEqual(a.admin("PUT", f"/api/admin/orders/{orders[0]['id']}", {"status": "weird"})[0], 400)
        self.assertEqual(a.admin("POST", "/api/admin/orders", {})[0], 405)
        for _ in range(40):
            if got: break
            time.sleep(.1)
        self.assertTrue(got, "webhook not called")
        msg = got[0]["content"]
        self.assertIn("<@&123456789>", msg); self.assertIn("Zed", msg); self.assertIn("× 2", msg); self.assertIn("#tickets", msg)
        self.assertEqual(got[0]["allowed_mentions"]["parse"], [])
        s, _, _, t = a.admin("POST", "/api/admin/discord/test", {"lang": "ar"}); self.assertTrue(t["ok"])
        self.assertEqual(len(got), 2); self.assertIn("طلب جديد", got[1]["content"])
        a.admin("PUT", "/api/admin/discord", {"clear_webhook": True})
        self.assertFalse(a.admin("GET", "/api/admin/discord")[3]["webhook_set"])
        st = a.admin("GET", "/api/admin/stats")[3]
        self.assertEqual(st["orders"], 1); self.assertEqual(st["revenue_done"], prod["price"] * 2)
        srv.shutdown()
        self.assertEqual(Client().req("GET", "/api/admin/orders")[0], 401)

    def test_07_visits_stats(self):
        c = Client()
        for p in ("/", "/shop", "/shop", "/news/1"):
            self.assertEqual(c.req("POST", "/api/hit", {"path": p})[0], 200)
        c.req("POST", "/api/hit", {"path": "/admin"}); c.req("POST", "/api/hit", {"path": "bad path"})
        st = self.admin_c.admin("GET", "/api/admin/stats")[3]
        self.assertEqual(st["visits_today"], 4); self.assertEqual(st["uniques_today"], 1)
        self.assertEqual(st["top_pages"][0]["path"], "/shop"); self.assertEqual(len(st["series"]), 14)
        self.assertTrue(isinstance(st["activity"], list))

    def test_08_backup_restore(self):
        a = self.admin_c
        up = a.admin("POST", "/api/admin/media?name=t.png", raw=PNG)[3]
        s, hd, raw, _ = a.admin("GET", "/api/admin/backup"); self.assertEqual(s, 200)
        self.assertEqual(hd["content-type"], "application/zip")
        z = zipfile.ZipFile(io.BytesIO(raw)); doc = json.loads(z.read("data.json"))
        self.assertIn("uploads/" + up["filename"], z.namelist())
        self.assertNotIn("password_hash", raw.decode("latin1"))
        n_before = len(doc["tables"]["news"])
        a.admin("POST", "/api/admin/news", {"title_ar": "بعد", "title_en": "After backup"})
        s, _, _, r = a.admin("POST", "/api/admin/restore", raw=raw)
        self.assertEqual(s, 200, r)
        self.assertEqual(len(a.admin("GET", "/api/admin/news")[3]["items"]), n_before)
        self.assertEqual(a.admin("GET", "/api/admin/me")[0], 200)  # admin account untouched
        self.assertEqual(a.admin("POST", "/api/admin/restore", raw=b"not a zip")[0], 400)
        bad = io.BytesIO()
        with zipfile.ZipFile(bad, "w") as zz: zz.writestr("data.json", json.dumps({"app": "other", "tables": {}}))
        self.assertEqual(a.admin("POST", "/api/admin/restore", raw=bad.getvalue())[0], 400)
        evil = io.BytesIO()
        with zipfile.ZipFile(evil, "w") as zz: zz.writestr("data.json", json.dumps({"app": "scrap", "tables": {"users": [{"id": 1}]}}))
        self.assertEqual(a.admin("POST", "/api/admin/restore", raw=evil.getvalue())[0], 400)   # users table not restorable
        self.assertEqual(Client().req("GET", "/api/admin/backup")[0], 401)


if __name__ == "__main__":
    unittest.main()
