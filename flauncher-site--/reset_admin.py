#!/usr/bin/env python3
"""
Reset the admin account to the shipped default.

    python3 reset_admin.py                 # admin / flauncher
    python3 reset_admin.py myname mypass   # custom username + password

Use this from the host if you forget the password. It overwrites
data/auth.json and signs out every existing session.
"""
import secrets
import sys
import time

import server


def main():
    username = sys.argv[1] if len(sys.argv) > 1 else server.DEFAULT_USER
    password = sys.argv[2] if len(sys.argv) > 2 else secrets.token_urlsafe(18)
    if len(password) < 8:
        print("Password must be at least 8 characters.")
        return 1

    salt = secrets.token_hex(16)
    doc = {
        "username": username,
        "salt": salt,
        "hash": server._derive(password, salt),
        # There is no built-in password to be "default" any more; a reset password is a chosen one.
        "isDefault": False,
        "secret": secrets.token_hex(32),
        "updated": time.time(),
    }
    server.save_auth(doc)
    print("Admin account reset.")
    print("  username: %s" % username)
    print("  password: %s" % password)
    print("Sign in at /fasterz — all previous sessions are now invalid.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
