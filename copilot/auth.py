"""Local operator-managed auth; dataset grants are not merchant ownership."""

import argparse
import getpass
import hashlib
import hmac
import json
import secrets
import sqlite3
import time
from pathlib import Path

PATH = Path(__file__).resolve().parent.parent / "runtime/auth.sqlite3"
DATASETS = ("cfpb", "uci", "treasury", "policy")


class Registry:
    def __init__(self, path=PATH):
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        self.db = sqlite3.connect(path, check_same_thread=False)
        self.db.executescript("""CREATE TABLE IF NOT EXISTS users(name TEXT PRIMARY KEY,tenant TEXT NOT NULL,salt BLOB,hash BLOB);
        CREATE TABLE IF NOT EXISTS grants(tenant TEXT,source TEXT,PRIMARY KEY(tenant,source));
        CREATE TABLE IF NOT EXISTS sessions(digest TEXT PRIMARY KEY,name TEXT,expires REAL);""")
        if "disabled" not in {
            r[1] for r in self.db.execute("PRAGMA table_info(users)")
        }:
            self.db.execute(
                "ALTER TABLE users ADD COLUMN disabled INTEGER NOT NULL DEFAULT 0"
            )
            self.db.commit()

    def user(self, name, tenant, password):
        if (
            not name
            or not tenant
            or len(name) > 80
            or len(tenant) > 80
            or len(password) < 14
        ):
            raise ValueError("invalid_input")
        salt = secrets.token_bytes(16)
        hashed = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, 600000)
        with self.db:
            self.db.execute(
                "INSERT INTO users(name,tenant,salt,hash) VALUES(?,?,?,?)",
                (name.casefold(), tenant, salt, hashed),
            )

    def login(self, name, password):
        row = self.db.execute(
            "SELECT salt,hash FROM users WHERE name=? AND disabled=0",
            (name.casefold(),),
        ).fetchone()
        salt, expected = row if row else (b"0" * 16, b"0" * 32)
        actual = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, 600000)
        if not row or not hmac.compare_digest(actual, expected):
            return None
        token = secrets.token_urlsafe(32)
        with self.db:
            self.db.execute(
                "INSERT INTO sessions VALUES(?,?,?)",
                (
                    hashlib.sha256(token.encode()).hexdigest(),
                    name.casefold(),
                    time.time() + 3600,
                ),
            )
        return token

    def identity(self, token):
        row = self.db.execute(
            "SELECT users.tenant FROM sessions JOIN users ON users.name=sessions.name WHERE digest=? AND expires>? AND users.disabled=0",
            (hashlib.sha256(token.encode()).hexdigest(), time.time()),
        ).fetchone()
        return row[0] if row else None

    def allowed(self, tenant):
        return {
            r[0]
            for r in self.db.execute(
                "SELECT source FROM grants WHERE tenant=?", (tenant,)
            )
        }

    def revoke(self, token):
        with self.db:
            self.db.execute(
                "DELETE FROM sessions WHERE digest=?",
                (hashlib.sha256(token.encode()).hexdigest(),),
            )

    def lifecycle(self, command, name, password=None):
        name = name.casefold()
        if not self.db.execute("SELECT 1 FROM users WHERE name=?", (name,)).fetchone():
            raise ValueError("unknown_user")
        with self.db:
            if command == "reset-password":
                if not password or len(password) < 14:
                    raise ValueError("password_too_short")
                salt = secrets.token_bytes(16)
                self.db.execute(
                    "UPDATE users SET salt=?,hash=? WHERE name=?",
                    (
                        salt,
                        hashlib.pbkdf2_hmac("sha256", password.encode(), salt, 600000),
                        name,
                    ),
                )
            else:
                self.db.execute(
                    "UPDATE users SET disabled=? WHERE name=?",
                    (int(command == "disable-user"), name),
                )
            self.db.execute("DELETE FROM sessions WHERE name=?", (name,))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument(
        "command",
        choices=(
            "create-user",
            "grant",
            "revoke-user",
            "status",
            "revoke-grant",
            "disable-user",
            "enable-user",
            "reset-password",
        ),
    )
    p.add_argument("--username")
    p.add_argument("--tenant")
    p.add_argument("--source", choices=DATASETS)
    a = p.parse_args()
    r = Registry()
    if a.command == "create-user":
        password = getpass.getpass("Password (minimum 14 characters): ")
        if password != getpass.getpass("Confirm password: "):
            raise ValueError("mismatch")
        r.user(a.username, a.tenant, password)
    elif a.command in ("disable-user", "enable-user", "reset-password"):
        password = None
        if a.command == "reset-password":
            password = getpass.getpass("New password (minimum14 characters): ")
            if password != getpass.getpass("Confirm password: "):
                raise ValueError("mismatch")
        r.lifecycle(a.command, a.username, password)
    elif a.command == "revoke-grant":
        if not a.tenant or a.source not in DATASETS:
            raise ValueError("invalid_grant")
        with r.db:
            r.db.execute(
                "DELETE FROM grants WHERE tenant=? AND source=?", (a.tenant, a.source)
            )
    elif a.command == "grant":
        if (
            not a.tenant
            or not a.source
            or not r.db.execute(
                "SELECT 1 FROM users WHERE tenant=?", (a.tenant,)
            ).fetchone()
        ):
            raise ValueError("existing_tenant_required")
        with r.db:
            r.db.execute(
                "INSERT OR IGNORE INTO grants VALUES(?,?)", (a.tenant, a.source)
            )
    elif a.command == "revoke-user":
        with r.db:
            r.db.execute("DELETE FROM sessions WHERE name=?", (a.username.casefold(),))
    print(
        json.dumps(
            {
                "users": r.db.execute("SELECT count(*) FROM users").fetchone()[0],
                "grants": r.db.execute("SELECT count(*) FROM grants").fetchone()[0],
            }
        )
    )


if __name__ == "__main__":
    main()
