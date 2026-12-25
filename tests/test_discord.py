"""In-Discord shop (HTTP interactions): Ed25519 verification, /shop, select, order modal."""
import json, os, sys, time, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from test_api import Base, Client

try:
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
    from cryptography.hazmat.primitives import serialization
except Exception:  # pragma: no cover
    Ed25519PrivateKey = None


@unittest.skipIf(Ed25519PrivateKey is None, "cryptography not installed")
class TestDiscordShop(Base):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.sk = Ed25519PrivateKey.generate()
        cls.pk = cls.sk.public_key().public_bytes(serialization.Encoding.Raw, serialization.PublicFormat.Raw).hex()

    def call(self, body, sign=True, key=None, ts=None):
        raw = json.dumps(body).encode(); ts = ts or str(int(time.time()))
        h = {}
        if sign:
            h = {"X-Signature-Ed25519": (key or self.sk).sign(ts.encode() + raw).hex(), "X-Signature-Timestamp": ts}
        return Client().req("POST", "/api/discord/interactions", headers=h, raw=raw)

    def test_01_pure_verifier_matches_library(self):
        from scrap.discord_bot import ed25519_verify
        for i in range(4):
            k = Ed25519PrivateKey.generate(); pub = k.public_key().public_bytes(serialization.Encoding.Raw, serialization.PublicFormat.Raw)
            m = os.urandom(20 + i); sig = k.sign(m)
            self.assertTrue(ed25519_verify(pub, m, sig))
            self.assertFalse(ed25519_verify(pub, m + b"x", sig))
            bad = bytearray(sig); bad[5] ^= 1
            self.assertFalse(ed25519_verify(pub, m, bytes(bad)))
        self.assertFalse(ed25519_verify(b"\0" * 32, b"m", b"\0" * 64))
        self.assertFalse(ed25519_verify(b"\1", b"m", b"\0" * 64))

    def test_02_requires_key_and_signature(self):
        self.assertEqual(self.call({"type": 1})[0], 401)                       # no key configured
        a = self.admin_c
        self.assertEqual(a.admin("PUT", "/api/admin/discord", {"discord_public_key": "zz"})[0], 400)
        self.assertEqual(a.admin("PUT", "/api/admin/discord", {"discord_public_key": self.pk})[0], 200)
        s, _, _, js = self.call({"type": 1}); self.assertEqual((s, js), (200, {"type": 1}))   # PING
        self.assertEqual(self.call({"type": 1}, sign=False)[0], 401)
        self.assertEqual(self.call({"type": 1}, key=Ed25519PrivateKey.generate())[0], 401)
        raw = json.dumps({"type": 1}).encode()
        s = Client().req("POST", "/api/discord/interactions", raw=raw + b" ",
                         headers={"X-Signature-Ed25519": self.sk.sign(b"1" + raw).hex(), "X-Signature-Timestamp": "1"})[0]
        self.assertEqual(s, 401)                                               # body tampered

    def test_03_shop_pick_order(self):
        self.admin_c.admin("PUT", "/api/admin/discord", {"discord_public_key": self.pk})
        s, _, _, js = self.call({"type": 2, "locale": "ar", "data": {"name": "shop"}})
        self.assertEqual(s, 200); self.assertEqual(js["type"], 4)
        menu = js["data"]["components"][0]["components"][0]
        self.assertEqual(menu["custom_id"], "pick"); self.assertTrue(1 <= len(menu["options"]) <= 25)
        self.assertIn("SCRAP", js["data"]["embeds"][0]["description"])
        slug = menu["options"][0]["value"]
        s, _, _, js = self.call({"type": 2, "locale": "en-US", "data": {"name": "shop", "options": [{"name": "category", "value": "nope"}]}})
        self.assertIn("لا توجد", js["data"]["content"])  # Arabic regardless of Discord locale
        s, _, _, js = self.call({"type": 3, "locale": "ar", "data": {"custom_id": "pick", "values": [slug]}})
        self.assertEqual(js["data"]["flags"], 64)
        btn = js["data"]["components"][0]["components"][0]; self.assertEqual(btn["custom_id"], "order:" + slug)
        s, _, _, js = self.call({"type": 3, "data": {"custom_id": btn["custom_id"]}})
        self.assertEqual(js["type"], 9)
        self.assertEqual([c["components"][0]["custom_id"] for c in js["data"]["components"]], ["ign", "note"])
        sub = {"type": 5, "locale": "ar", "member": {"user": {"id": "123456789", "username": "tester"}},
               "data": {"custom_id": "om:" + slug, "components": [
                   {"type": 1, "components": [{"type": 4, "custom_id": "ign", "value": "Buyer1"}]},
                   {"type": 1, "components": [{"type": 4, "custom_id": "note", "value": "hello"}]}]}}
        s, _, _, js = self.call(sub); self.assertEqual(s, 200); self.assertIn("✅", js["data"]["content"])
        orders = self.admin_c.admin("GET", "/api/admin/orders")[3]["items"]
        o = [x for x in orders if x["buyer"] == "Buyer1"][0]
        self.assertEqual((o["discord"], o["note"]), ("tester", "hello"))
        s, _, _, js = self.call({**sub, "data": {**sub["data"], "custom_id": "om:no-such"}})
        self.assertIn("غير متوفر", js["data"]["content"])
        self.assertEqual(self.call({"type": 99})[1] if False else self.call({"type": 99})[0], 200)

    def test_04_shop_soon_mode(self):
        a = self.admin_c
        a.admin("PUT", "/api/admin/discord", {"discord_public_key": self.pk})
        a.admin("PUT", "/api/admin/settings", {"shop_soon": "1"}); a.admin("POST", "/api/admin/publish")
        s, _, _, js = self.call({"type": 2, "locale": "ar", "data": {"name": "shop"}})
        self.assertIn("قريباً", js["data"]["content"])

    def test_05_buylist(self):
        a = self.admin_c
        a.admin("PUT", "/api/admin/discord", {"discord_public_key": self.pk})
        a.admin("PUT", "/api/admin/settings", {"shop_soon": "0"}); a.admin("POST", "/api/admin/publish")
        pub = lambda: Client().req("GET", "/api/buylist")[3]["items"]
        self.assertEqual(pub(), [])
        s, _, _, r = a.admin("POST", "/api/admin/buylist", {"name_ar": "نحاس", "name_en": "Copper", "price": 250, "note_ar": "نظيف"})
        self.assertEqual(s, 201, r)
        s, _, _, r2 = a.admin("POST", "/api/admin/buylist", {"name_ar": "مخفي", "name_en": "Hidden", "price": 5, "active": 0})
        self.assertEqual(s, 201)
        self.assertEqual([x["name_en"] for x in pub()], ["Copper"])               # inactive hidden
        self.assertEqual(a.admin("POST", "/api/admin/buylist", {"name_ar": "x", "name_en": "x", "price": -1})[0], 400)
        self.assertEqual(Client().req("GET", "/api/admin/buylist")[0], 401)       # admin-only
        st, hd, body, _ = Client().req("GET", "/sell"); self.assertEqual(st, 200)
        # discord: shop message has the buy button, which lists active items only
        s, _, _, js = self.call({"type": 2, "data": {"name": "shop"}})
        btn = js["data"]["components"][1]["components"][0]; self.assertEqual(btn["custom_id"], "buylist")
        s, _, _, js = self.call({"type": 3, "data": {"custom_id": "buylist"}})
        d = js["data"]["embeds"][0]["description"]
        self.assertIn("نحاس", d); self.assertIn("250 عملة SCRAP", d); self.assertNotIn("مخفي", d)
        # undo-able + backup carries it
        s, _, raw, _ = a.admin("GET", "/api/admin/backup"); self.assertEqual(s, 200)
        import io, zipfile
        data = json.loads(zipfile.ZipFile(io.BytesIO(raw)).read("data.json"))
        self.assertEqual(len(data["tables"]["buylist"]), 2)
        self.assertEqual(a.admin("DELETE", f"/api/admin/buylist/{r['id']}")[0], 200)
        self.assertEqual(pub(), [])

    def test_06_currency_setting(self):
        a = self.admin_c
        a.admin("PUT", "/api/admin/discord", {"discord_public_key": self.pk})
        a.admin("PUT", "/api/admin/settings", {"shop_soon": "0", "currency": {"ar": "SC", "en": "SC"}}); a.admin("POST", "/api/admin/publish")
        s, _, _, js = self.call({"type": 2, "data": {"name": "shop"}})
        d = js["data"]["embeds"][0]["description"]
        self.assertRegex(d, r"\d SC\n|\d SC$"); self.assertNotIn("عملة", d)
        self.assertEqual(Client().req("GET", "/api/boot")[3]["settings"]["currency"]["ar"], "SC")
        a.admin("PUT", "/api/admin/settings", {"currency": {"ar": "-", "en": "-"}}); a.admin("POST", "/api/admin/publish")
        s, _, _, js = self.call({"type": 2, "data": {"name": "shop"}})
        self.assertNotIn("عملة", js["data"]["embeds"][0]["description"]); self.assertNotIn(" -", js["data"]["embeds"][0]["description"])
        a.admin("PUT", "/api/admin/settings", {"currency": {"ar": "", "en": ""}}); a.admin("POST", "/api/admin/publish")
        s, _, _, js = self.call({"type": 2, "data": {"name": "shop"}})
        self.assertIn("عملة SCRAP", js["data"]["embeds"][0]["description"])             # empty -> default

    def test_07_sell_offers(self):
        a = self.admin_c
        c = Client()
        self.assertEqual(c.admin("POST", "/api/sell-offers", {"item": "نحاس", "seller": "Abu Test"})[0], 401)   # login required
        self.assertEqual(c.register("abu_seller")[0], 201)
        ok = {"item": "نحاس", "qty": 5, "price": 900, "seller": "Abu Test", "discord": "abu#1", "note": "جاهز"}
        s, _, _, r = c.admin("POST", "/api/sell-offers", ok)
        self.assertEqual(s, 200, r); self.assertTrue(r["ok"])
        # validation + honeypot (silently accepted, nothing stored)
        self.assertEqual(c.admin("POST", "/api/sell-offers", {**ok, "seller": "x"})[0], 400)
        self.assertEqual(c.admin("POST", "/api/sell-offers", {**ok, "item": ""})[0], 400)
        self.assertEqual(c.admin("POST", "/api/sell-offers", {**ok, "price": -5})[0], 400)
        s, _, _, hp = c.admin("POST", "/api/sell-offers", {**ok, "website": "bot"}); self.assertEqual(s, 200)
        # admin only, no create from admin, status can change
        self.assertEqual(Client().req("GET", "/api/admin/selloffers")[0], 401)
        s, _, _, lst = a.admin("GET", "/api/admin/selloffers"); self.assertEqual(s, 200)
        items = lst["items"]; self.assertEqual(len(items), 1); self.assertEqual(items[0]["status"], "new")
        self.assertIn(a.admin("POST", "/api/admin/selloffers", ok)[0], (400, 403, 404, 405))
        s, _, _, u = a.admin("PUT", f"/api/admin/selloffers/{items[0]['id']}", {"status": "done", "admin_note": "اشتريناه"})
        self.assertEqual(s, 200, u)
        self.assertEqual(a.admin("GET", "/api/admin/stats")[3]["selloffers_new"], 0)
        # backup carries it
        import io, zipfile
        s, _, raw, _ = a.admin("GET", "/api/admin/backup")
        data = json.loads(zipfile.ZipFile(io.BytesIO(raw)).read("data.json"))
        self.assertEqual(len(data["tables"]["selloffers"]), 1)
        # rate limit: 6 per hour per IP (1 stored + 3 rejected above did not count after validation errors)
        codes = [c.admin("POST", "/api/sell-offers", ok)[0] for _ in range(8)]
        self.assertIn(429, codes)

    def test_08_guarantees(self):
        a = self.admin_c
        pub = lambda: Client().req("GET", "/api/guarantees")[3]["items"]
        self.assertEqual(pub(), [])
        ok = {"buyer": "Ahmad", "item_ar": "سيف", "item_en": "Blade", "video_url": "https://youtu.be/dQw4w9WgXcQ"}
        s, _, _, r = a.admin("POST", "/api/admin/guarantees", ok)
        self.assertIn(s, (200, 201))
        s2, _, _, r2 = a.admin("POST", "/api/admin/guarantees", {"buyer": "Hidden", "active": 0})
        self.assertIn(s2, (200, 201))
        self.assertEqual([g["buyer"] for g in pub()], ["Ahmad"])                       # inactive stays hidden
        self.assertEqual(a.admin("POST", "/api/admin/guarantees", {**ok, "video_url": "javascript:alert(1)"})[0], 400)
        self.assertEqual(a.admin("POST", "/api/admin/guarantees", {"buyer": ""})[0], 400)
        self.assertEqual(Client().req("GET", "/api/admin/guarantees")[0], 401)         # admin-only
        self.assertEqual(Client().req("POST", "/api/admin/guarantees", ok)[0], 401)
        self.assertEqual(a.admin("DELETE", f"/api/admin/guarantees/{r['id']}")[0], 200)
        a.admin("DELETE", f"/api/admin/guarantees/{r2['id']}")
        self.assertEqual(pub(), [])

    def test_09_guarantee_video_upload(self):
        a = self.admin_c
        mp4 = b"\x00\x00\x00\x18ftypmp42\x00\x00\x00\x00mp42isom" + b"x" * 5000
        s, _, _, up = a.admin("POST", "/api/admin/media-video?name=clip.mp4", raw=mp4)
        self.assertEqual(s, 200); self.assertTrue(up["url"].startswith("/uploads/") and up["url"].endswith(".mp4"))
        self.assertEqual(a.admin("POST", "/api/admin/media-video?name=x.mp4", raw=b"MZ\x90\x00 not a video")[0], 415)
        self.assertEqual(a.admin("POST", "/api/admin/media-video?name=x.mp4", raw=b"")[0], 400)
        self.assertEqual(Client().req("POST", "/api/admin/media-video", raw=mp4)[0], 401)
        s, _, _, g = a.admin("POST", "/api/admin/guarantees", {"buyer": "Vid", "item_ar": "x", "video_url": up["url"]})
        self.assertIn(s, (200, 201))
        import http.client as hc
        conn = hc.HTTPConnection("127.0.0.1", 8123, timeout=5)
        conn.request("GET", up["url"], headers={"Range": "bytes=0-9"}); r = conn.getresponse(); data = r.read()
        self.assertEqual(r.status, 206); self.assertEqual(len(data), 10); self.assertEqual(r.getheader("Content-Type"), "video/mp4")
        names = [m["filename"] for m in a.admin("GET", "/api/admin/media")[3]["items"]]
        self.assertNotIn(up["filename"], names)                                         # videos never show in the image library
        a.admin("DELETE", f"/api/admin/guarantees/{g['id']}")


if __name__ == "__main__":
    unittest.main()
