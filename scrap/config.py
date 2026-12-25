"""Central configuration. Everything is driven by environment variables."""
import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
PUBLIC_DIR = BASE_DIR / "public"
DATA_DIR = Path(os.environ.get("SCRAP_DATA_DIR", BASE_DIR / "data"))
DB_PATH = DATA_DIR / "scrap.db"
UPLOAD_DIR = DATA_DIR / "uploads"

SITE_URL = os.environ.get("SCRAP_SITE_URL", "http://localhost:8000").rstrip("/")
HOST = os.environ.get("SCRAP_HOST", "127.0.0.1")
PORT = int(os.environ.get("SCRAP_PORT", "8000"))

# Set SCRAP_TRUST_PROXY=1 only when running behind Nginx (it sets X-Real-IP).
TRUST_PROXY = os.environ.get("SCRAP_TRUST_PROXY", "0") == "1"
SECURE_COOKIES = os.environ.get(
    "SCRAP_SECURE_COOKIES", "1" if SITE_URL.startswith("https://") else "0"
) == "1"

SITE_NAME = "SCRAP"
LANGS = ("ar", "en")
DEFAULT_LANG = "ar"

SESSION_HOURS = 12
MAX_JSON_BYTES = 256 * 1024
MAX_UPLOAD_BYTES = 5 * 1024 * 1024
MAX_VIDEO_BYTES = 40 * 1024 * 1024
LOGIN_MAX_FAILS = 5
LOGIN_LOCK_MINUTES = 15
