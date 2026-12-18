"""Password hashing, sessions, CSRF, rate limiting and the first-run admin."""
import base64
import hashlib
import hmac
import os
import re
import secrets
import threading
import time
from collections import defaultdict, deque

from . import config, db

# ---------------------------------------------------------------- passwords
_N_EXP, _R, _P = 15, 8, 1


def hash_password(password: str) -> str:
    salt = os.urandom(16)
    dk = hashlib.scrypt(password.encode(), salt=salt, n=2 ** _N_EXP, r=_R, p=_P,
                        maxmem=128 * 1024 * 1024, dklen=32)
    b64 = lambda b: base64.b64encode(b).decode()
    return f"scrypt${_N_EXP}${_R}${_P}${b64(salt)}${b64(dk)}"


def verify_password(password: str, stored: str) -> bool:
    try:
        _, n_exp, r, p, salt, dk = stored.split("$")
        salt, dk = base64.b64decode(salt), base64.b64decode(dk)
        calc = hashlib.scrypt(password.encode(), salt=salt, n=2 ** int(n_exp), r=int(r),
                              p=int(p), maxmem=128 * 1024 * 1024, dklen=len(dk))
        return hmac.compare_digest(calc, dk)
    except Exception:
        return False


_DUMMY_HASH = None


def burn_time(password: str):
    """Constant-ish work for unknown usernames so timing does not reveal them."""
    global _DUMMY_HASH
    if _DUMMY_HASH is None:
        _DUMMY_HASH = hash_password("dummy-password-1")
    verify_password(password, _DUMMY_HASH)


def password_problem(pw: str):
    """Return an error code when the password is too weak, else None."""
    if len(pw) < 10 or len(pw) > 200:
        return "weak_password"
    if not re.search(r"[A-Za-z\u0600-\u06FF]", pw) or not re.search(r"\d", pw):
        return "weak_password"
    return None


# ----------------------------------------------------------------- secrets
_secret = None


def secret_key() -> bytes:
    global _secret
    if _secret is None:
        path = config.DATA_DIR / "secret.key"
        config.DATA_DIR.mkdir(parents=True, exist_ok=True)
        if not path.exists():
            fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
            with os.fdopen(fd, "wb") as f:
                f.write(secrets.token_bytes(32))
        _secret = path.read_bytes()
    return _secret


def ip_hash(ip: str) -> str:
    return hmac.new(secret_key(), ip.encode(), hashlib.sha256).hexdigest()[:24]


# ---------------------------------------------------------------- sessions
def _th(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def create_session(user_id: int, ip: str, ua: str):
    token, csrf = secrets.token_urlsafe(32), secrets.token_urlsafe(24)
    now = int(time.time())
    db.execute(
        "INSERT INTO sessions(token_hash,user_id,csrf,expires_at,created_at,ip,ua) VALUES(?,?,?,?,?,?,?)",
        (_th(token), user_id, csrf, now + config.SESSION_HOURS * 3600, now, ip, (ua or "")[:200]),
    )
    return token, csrf


def get_session(token: str):
    if not token:
        return None
    row = db.one(
        "SELECT s.token_hash, s.csrf, s.expires_at, u.id AS user_id, u.username, u.role, u.must_change "
        "FROM sessions s JOIN users u ON u.id = s.user_id WHERE s.token_hash=? AND s.expires_at>?",
        (_th(token), int(time.time())),
    )
    return row


def destroy_session(token: str):
    db.execute("DELETE FROM sessions WHERE token_hash=?", (_th(token),))


def destroy_user_sessions(user_id: int, except_hash: str = None):
    if except_hash:
        db.execute("DELETE FROM sessions WHERE user_id=? AND token_hash<>?", (user_id, except_hash))
    else:
        db.execute("DELETE FROM sessions WHERE user_id=?", (user_id,))


def purge_expired():
    db.execute("DELETE FROM sessions WHERE expires_at<=?", (int(time.time()),))


# ------------------------------------------------------------ rate limiting
class RateLimiter:
    def __init__(self):
        self._hits = defaultdict(deque)
        self._lock = threading.Lock()
        self._last_gc = time.time()

    def hit(self, key: str, limit: int, window: int) -> bool:
        """Record an attempt. Returns False when the limit is exceeded."""
        now = time.time()
        with self._lock:
            q = self._hits[key]
            while q and q[0] <= now - window:
                q.popleft()
            if len(q) >= limit:
                return False
            q.append(now)
            if now - self._last_gc > 600:
                self._last_gc = now
                for k in [k for k, v in self._hits.items() if not v or v[-1] <= now - 3600]:
                    del self._hits[k]
            return True


limiter = RateLimiter()


# ------------------------------------------------------------- first admin
def bootstrap_admin():
    """Create the first admin when the database has no users.

    SCRAP_ADMIN_PASSWORD, when set (6+ chars), is the operator's explicit choice and is used as given.
    Without it a strong random password is generated and saved to data/INITIAL_ADMIN_PASSWORD.txt.
    """
    if db.scalar("SELECT COUNT(*) FROM users"):
        return
    username = os.environ.get("SCRAP_ADMIN_USER", "admin").strip() or "admin"
    password = os.environ.get("SCRAP_ADMIN_PASSWORD", "")
    explicit = 6 <= len(password) <= 200
    if not explicit:
        password = secrets.token_urlsafe(12) + "7"
    db.execute(
        "INSERT INTO users(username,password_hash,role,must_change,created_at) VALUES(?,?,?,?,?)",
        (username, hash_password(password), "owner", 0 if explicit else 1, int(time.time())),
    )
    if explicit:
        print(f"[SCRAP] First admin '{username}' created with the password from SCRAP_ADMIN_PASSWORD.")
        if password_problem(password):
            print("[SCRAP] NOTE: that password is short/simple. Change it from the admin panel (My account) once the site is public.")
    else:
        path = config.DATA_DIR / "INITIAL_ADMIN_PASSWORD.txt"
        fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
        with os.fdopen(fd, "w") as f:
            f.write(f"username: {username}\npassword: {password}\n"
                    "Change this password after the first login, then delete this file.\n")
        print(f"[SCRAP] First admin created. Credentials saved to {path}")
