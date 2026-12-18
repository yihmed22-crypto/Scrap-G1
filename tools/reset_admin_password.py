#!/usr/bin/env python3
"""Set (or reset) an admin password directly in the database. Use when you forgot it.

    sudo -u scrap SCRAP_DATA_DIR=/var/lib/scrap python3 tools/reset_admin_password.py admin "NEW_PASSWORD"

Also unlocks the account and signs out all its sessions. Creates the user (as owner) if it does not exist.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from scrap import db, security  # noqa: E402

if len(sys.argv) != 3 or len(sys.argv[2]) < 6:
    sys.exit('usage: reset_admin_password.py <username> "<password, 6+ characters>"')
user, pw = sys.argv[1], sys.argv[2]
db.init()
row = db.one("SELECT id FROM users WHERE username=?", (user,))
if row:
    db.execute("UPDATE users SET password_hash=?, must_change=0, failed_attempts=0, locked_until=0 WHERE id=?",
               (security.hash_password(pw), row["id"]))
    security.destroy_user_sessions(row["id"])
    print(f"Password for '{user}' updated.")
else:
    import time
    db.execute("INSERT INTO users(username,password_hash,role,must_change,created_at) VALUES(?,?,?,?,?)",
               (user, security.hash_password(pw), "owner", 0, int(time.time())))
    print(f"User '{user}' created.")
