"""Registers the /shop slash command for the SCRAP Discord shop (run once on your PC).

Needs: Application ID and Bot Token (Discord Developer Portal). The token is only used for this one
request and is NOT saved anywhere. Needs internet (Discord API), so run it on a normal computer.
"""
import json, os, sys, urllib.request, urllib.error, getpass

try:  # phone keyboards can send stray non-UTF-8 bytes; ignore them instead of crashing
    sys.stdin.reconfigure(errors="ignore")
except Exception:
    pass

ARG_ID = sys.argv[1] if len(sys.argv) > 1 else ""   # optional: python3 register_discord_commands.py <APPLICATION_ID>
SITE = ("https://g1.pythonanywhere.com" if ARG_ID else (input("Site URL [https://g1.pythonanywhere.com]: ").strip() or "https://g1.pythonanywhere.com")).rstrip("/")
if not SITE.startswith("http"):
    SITE = "https://g1.pythonanywhere.com"
APP_ID = "".join(ch for ch in (ARG_ID or input("Application ID: ")) if ch.isdigit())
if not APP_ID:
    sys.exit("Application ID is empty. Paste the number (digits only) and try again.")
TOKEN_FILE = os.path.expanduser("~/discord_token.txt")   # easier on phones: paste the token into this file
if os.path.exists(TOKEN_FILE):
    TOKEN = "".join(open(TOKEN_FILE, encoding="utf-8", errors="ignore").read().split())
    print("Using token from", TOKEN_FILE, "(the file is deleted after this run)")
else:
    TOKEN = "".join(getpass.getpass("Bot Token (hidden while typing): ").split())
print("Token received: %d characters" % len(TOKEN))
if len(TOKEN) < 50:
    sys.exit("Token looks empty/too short. Copy the full token and try again.")

cats = []
try:
    with urllib.request.urlopen(SITE + "/api/boot", timeout=20) as r:
        for c in json.load(r).get("categories", [])[:25]:
            cats.append({"name": c["name_ar"][:100], "name_localizations": {"en-US": c["name_en"][:100]}, "value": c["slug"]})
except Exception as e:
    print("Could not read categories from the site (continuing without them):", e)

opt = {"type": 3, "name": "category", "name_localizations": {"ar": "الفئة"},
       "description": "Item category", "description_localizations": {"ar": "فئة المنتجات"}, "required": False}
if cats:
    opt["choices"] = cats
cmd = [{"name": "shop", "name_localizations": {"ar": "متجر"}, "type": 1,
        "description": "Open the SCRAP shop", "description_localizations": {"ar": "افتح متجر سكراب"}, "options": [opt]}]

import atexit
atexit.register(lambda: os.path.exists(TOKEN_FILE) and os.remove(TOKEN_FILE))

req = urllib.request.Request(f"https://discord.com/api/v10/applications/{APP_ID}/commands", method="PUT",
                             data=json.dumps(cmd).encode(),
                             headers={"Authorization": "Bot " + TOKEN, "Content-Type": "application/json",
                                      "User-Agent": "DiscordBot (https://github.com/yihmed22-crypto/Scrap-G1, 1.0)"})
try:
    with urllib.request.urlopen(req, timeout=20) as r:
        print("OK - command registered:", [c["name"] for c in json.load(r)])
except urllib.error.HTTPError as e:
    print("FAILED", e.code, e.read().decode()[:400]); sys.exit(1)
