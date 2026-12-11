#!/usr/bin/env python3
"""
F Launcher — application server (Python standard library only).

    python3 server.py [port]

Routes
    /                     home (server rendered from data/site.json)
    /news  /news/<slug>   news index and article pages
    /download             download page
    /fasterz              sign-in screen + admin dashboard (session required)
    /api/content          GET current content, PUT to save
    /api/schema           field schema used by the dashboard
    /api/upload           POST {name, data:<base64>} -> {path}
    /api/reset            POST -> restore the shipped defaults
    /static/* /uploads/*  assets
"""
import base64
import copy
import hashlib
import hmac
import json
import mimetypes
import os
import posixpath
import re
import secrets
import sys
import threading
import time
import traceback
from http.cookies import SimpleCookie
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, unquote, urlparse

import fl_store
import render
import seo
import supabase_auth
from defaults import DEFAULTS
from schema import SCHEMA

ROOT = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(ROOT, "data")
CONTENT = os.path.join(DATA_DIR, "site.json")
BACKUP = os.path.join(DATA_DIR, "site.prev.json")
UPLOADS = os.path.join(ROOT, "uploads")
AUTH_FILE = os.path.join(DATA_DIR, "auth.json")
COOKIE = "fl_session"
# Player-facing JSON endpoints. Everything else under /api/ belongs to the dashboard and needs an admin session;
# these four do not, because they act on the caller's own Supabase token and the database decides what is allowed.
PUBLIC_API = ("/api/account/overview", "/api/fplus/checkout", "/api/store/buy", "/api/content/public",
              "/api/partnership/apply", "/api/support/ticket")

DASH = "/fasterz"          # public URL of the dashboard (the folder on disk stays "admin")
DASH_DIR = "admin"


def is_dash(path):
    """True for /fasterz and anything under it."""
    return path == DASH or path.startswith(DASH + "/")


DEFAULT_USER = "admin"
# There is deliberately no default password any more. A dashboard reachable at /fasterz with admin/flauncher is an
# open door on a published site; if no password is configured one is generated and printed once, and the only way
# to reach the dashboard on a serverless host is a Supabase account whose profiles.role is 'admin'.
PBKDF2_ROUNDS = 200_000
SESSION_DAYS = 7

class BadRequest(Exception):
    """Raised by request parsing to produce a clean JSON 4xx instead of a dead socket."""

    def __init__(self, message, code=400):
        super().__init__(message)
        self.message = message
        self.code = code


_lock = threading.RLock()
MAX_UPLOAD = 12 * 1024 * 1024


# --------------------------------------------------------------- store
def deep_merge(base, override):
    """Keep the shape of base, take values from override."""
    if isinstance(base, dict) and isinstance(override, dict):
        out = {}
        for k, v in base.items():
            out[k] = deep_merge(v, override[k]) if k in override else copy.deepcopy(v)
        for k, v in override.items():
            if k not in out:
                out[k] = copy.deepcopy(v)
        return out
    if isinstance(base, list) and isinstance(override, list):
        return copy.deepcopy(override)
    if override is None and base is not None:
        return copy.deepcopy(base)
    return copy.deepcopy(override)


def _file_content():
    """The content document as it sits on disk (the seed on a serverless host)."""
    try:
        if os.path.exists(CONTENT):
            with open(CONTENT, encoding="utf-8") as fh:
                return deep_merge(DEFAULTS, json.load(fh))
    except Exception:
        traceback.print_exc()
    return copy.deepcopy(DEFAULTS)


def load_content():
    """Content from the database when the server is configured for it, else from the file.

    On Vercel `data/` is read-only and every write is thrown away, so a dashboard edit that "saved" would vanish on
    the next request. That is why the database comes first: it is the only place an edit survives a redeploy.
    """
    if fl_store.content_db_enabled():
        remote = fl_store.load_content()
        if isinstance(remote, dict) and remote:
            return deep_merge(DEFAULTS, remote)
        seed = _file_content()
        fl_store.seed_content(seed)
        return seed
    os.makedirs(DATA_DIR, exist_ok=True)
    if not os.path.exists(CONTENT):
        save_content(copy.deepcopy(DEFAULTS), backup=False)
        return copy.deepcopy(DEFAULTS)
    return _file_content()


def save_content(doc, backup=True, token=None):
    """Store the document. Returns True when it is durable somewhere.

    When the database is configured the write must land there; a silent fallback to a read-only file would tell the
    dashboard "Saved" and lose the edit, which is the exact bug this exists to prevent.
    """
    global _LAST_SAVED
    if backup:
        _LAST_SAVED = load_content()
    if fl_store.content_db_enabled():
        ok, message = fl_store.save_content(doc, token=token)
        if not ok:
            sys.stderr.write("[content] database save failed: %s\n" % message)
            raise IOError("Could not save content: %s" % message)
        return True
    os.makedirs(DATA_DIR, exist_ok=True)
    with _lock:
        if backup and os.path.exists(CONTENT):
            try:
                with open(CONTENT, encoding="utf-8") as fh:
                    prev = fh.read()
                with open(BACKUP, "w", encoding="utf-8") as fh:
                    fh.write(prev)
            except Exception:
                pass
        tmp = CONTENT + ".tmp"
        with open(tmp, "w", encoding="utf-8") as fh:
            json.dump(doc, fh, ensure_ascii=False, indent=2)
            fh.flush()
            os.fsync(fh.fileno())
        os.replace(tmp, CONTENT)
    return True


_LAST_SAVED = None


def get_prev():
    """The previous document: in memory (works on a read-only host), else the backup file."""
    if isinstance(_LAST_SAVED, dict):
        return _LAST_SAVED
    try:
        with open(BACKUP, encoding="utf-8") as fh:
            return json.load(fh)
    except Exception:
        return None


# --------------------------------------------------------------- auth
def _derive(password, salt_hex):
    return hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"),
                               bytes.fromhex(salt_hex), PBKDF2_ROUNDS).hex()


def _write_json(path, doc):
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(doc, fh, ensure_ascii=False, indent=2)
        fh.flush()
        os.fsync(fh.fileno())
    os.replace(tmp, path)


_auth_cache = {"doc": None}


def _env_secret():
    """The cookie signing secret. On a serverless host this MUST come from the environment: each instance has its
    own read-only filesystem, so a file-backed secret would differ per instance and every session would flap."""
    raw = (os.environ.get("SITE_SESSION_SECRET") or "").strip()
    if not raw:
        return None
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def _env_admin_password():
    return (os.environ.get("SITE_ADMIN_PASSWORD") or "").strip()


def load_auth():
    with _lock:
        secret = _env_secret()
        env_pass = _env_admin_password()
        env_user = (os.environ.get("SITE_ADMIN_USER") or DEFAULT_USER).strip() or DEFAULT_USER

        doc = None
        if os.path.exists(AUTH_FILE):
            try:
                with open(AUTH_FILE, encoding="utf-8") as fh:
                    candidate = json.load(fh)
                if all(k in candidate for k in ("username", "salt", "hash", "secret")):
                    doc = candidate
            except Exception:
                traceback.print_exc()

        if doc is None:
            password = env_pass or secrets.token_urlsafe(18)
            salt = secrets.token_hex(16)
            doc = {
                "username": env_user,
                "salt": salt,
                "hash": _derive(password, salt),
                "isDefault": not bool(env_pass),
                "secret": secret or secrets.token_hex(32),
                "updated": time.time(),
            }
            try:
                os.makedirs(DATA_DIR, exist_ok=True)
                _write_json(AUTH_FILE, doc)
            except Exception:
                # read-only filesystem (serverless): keep it in memory for this instance
                pass
            if not env_pass:
                sys.stderr.write(
                    "[auth] no SITE_ADMIN_PASSWORD set; this instance's dashboard password is: %s\n" % password
                )
        else:
            if secret:
                doc["secret"] = secret
            if env_pass:
                # an environment password always wins, so rotating it does not require a filesystem
                if not check_password(doc, env_pass):
                    set_password(doc, env_pass)
                    try:
                        _write_json(AUTH_FILE, doc)
                    except Exception:
                        pass
            doc["username"] = env_user if env_pass else doc.get("username", env_user)
        _auth_cache["doc"] = doc
        return doc


def save_auth(doc):
    with _lock:
        os.makedirs(DATA_DIR, exist_ok=True)
        _write_json(AUTH_FILE, doc)


def set_password(doc, password):
    doc["salt"] = secrets.token_hex(16)
    doc["hash"] = _derive(password, doc["salt"])
    doc["isDefault"] = False
    doc["updated"] = time.time()


def check_password(doc, password):
    try:
        return hmac.compare_digest(_derive(password, doc["salt"]), doc["hash"])
    except Exception:
        return False


def make_token(auth, days=SESSION_DAYS):
    exp = int(time.time()) + days * 86400
    payload = "%s:%d" % (auth["username"], exp)
    sig = hmac.new(bytes.fromhex(auth["secret"]), payload.encode(), hashlib.sha256).hexdigest()
    return base64.urlsafe_b64encode(payload.encode()).decode().rstrip("=") + "." + sig


def read_token(token, auth):
    """Return the username if the cookie is valid and unexpired."""
    try:
        b64, sig = token.split(".", 1)
        padded = b64 + "=" * (-len(b64) % 4)
        payload = base64.urlsafe_b64decode(padded.encode()).decode()
        expected = hmac.new(bytes.fromhex(auth["secret"]), payload.encode(), hashlib.sha256).hexdigest()
        if not hmac.compare_digest(sig, expected):
            return None
        user, exp = payload.rsplit(":", 1)
        if int(exp) < time.time():
            return None
        if user != auth["username"]:
            return None
        return user
    except Exception:
        return None


# simple in-memory throttle for failed logins
_attempts = {}
_attempt_lock = threading.Lock()


def login_blocked(ip):
    now = time.time()
    with _attempt_lock:
        hits = [t for t in _attempts.get(ip, []) if now - t < 300]
        _attempts[ip] = hits
        return len(hits) >= 8


def note_failure(ip):
    with _attempt_lock:
        _attempts.setdefault(ip, []).append(time.time())


def clear_failures(ip):
    with _attempt_lock:
        _attempts.pop(ip, None)


# --------------------------------------------------------------- server
class Handler(BaseHTTPRequestHandler):
    server_version = "FLauncher/1.0"
    protocol_version = "HTTP/1.1"

    # ---- helpers
    def log_message(self, fmt, *args):
        sys.stderr.write("%s  %s\n" % (time.strftime("%H:%M:%S"), fmt % args))

    def send(self, code, body, ctype="text/html; charset=utf-8", extra=None):
        if isinstance(body, str):
            body = body.encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "strict-origin-when-cross-origin")
        self.send_header("Permissions-Policy", "geolocation=(), camera=(), microphone=()")
        self.send_header("Cross-Origin-Opener-Policy", "same-origin")
        self.send_header("X-Frame-Options", "DENY")
        self.send_header("Strict-Transport-Security", "max-age=31536000; includeSubDomains")
        if ctype.startswith("text/html"):
            # Inline style/script is required by this design (the pages carry their own CSS variables and handlers),
            # so the policy pins everything else down: no third-party script, no framing, no form posts off-site.
            self.send_header(
                "Content-Security-Policy",
                "default-src 'self'; img-src 'self' data: https:; font-src 'self' data:; "
                "style-src 'self' 'unsafe-inline'; script-src 'self' 'unsafe-inline'; "
                "connect-src 'self' https://hdykkapxsbtbcogkvzaf.supabase.co; "
                "frame-ancestors 'none'; base-uri 'self'; form-action 'self'",
            )
        if self.path.startswith(DASH) or self.path.startswith("/api/"):
            self.send_header("X-Robots-Tag", "noindex, nofollow")
        for k, v in (extra or {}).items():
            self.send_header(k, v)
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(body)

    def drain_body(self):
        """Read and discard an unread request body.

        Every early return (401, 403, redirect) used to leave POST bytes in the socket; with keep-alive the next
        parse then treated the JSON as a request line and logged "Bad request syntax". Draining first costs one read
        and keeps a single connection usable after an error.
        """
        if getattr(self, "_body_read", False):
            return
        self._body_read = True
        try:
            n = int(self.headers.get("Content-Length") or 0)
        except (TypeError, ValueError):
            return
        if 0 < n <= MAX_UPLOAD:
            try:
                self.rfile.read(n)
            except Exception:
                self.close_connection = True

    def json(self, code, payload):
        self.drain_body()
        self.send(code, json.dumps(payload, ensure_ascii=False), "application/json; charset=utf-8",
                  {"Cache-Control": "no-store"})

    def file(self, path, cache="public, max-age=300", inert=False):
        if not os.path.isfile(path):
            return self.not_found()
        ctype = mimetypes.guess_type(path)[0] or "application/octet-stream"
        with open(path, "rb") as fh:
            body = fh.read()
        extra = {"Cache-Control": cache}
        if inert:
            # uploaded files are data, never code
            extra["Content-Security-Policy"] = "default-src 'none'; sandbox"
            extra["Content-Disposition"] = "inline"
        self.send(200, body, ctype, extra)

    def read_json(self):
        try:
            n = int(self.headers.get("Content-Length") or 0)
        except (TypeError, ValueError):
            raise BadRequest("Bad Content-Length")
        if n <= 0:
            self._body_read = True
            return None
        if n > MAX_UPLOAD:
            # drain a little so the client can actually read our 413, then close the connection
            try:
                self.rfile.read(min(n, 256 * 1024))
            except Exception:
                pass
            self.close_connection = True
            raise BadRequest("Payload too large (max 12 MB)", 413)
        raw = self.rfile.read(n)
        self._body_read = True
        if len(raw) < n:
            self.close_connection = True
            raise BadRequest("Incomplete request body")
        try:
            return json.loads(raw.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError):
            raise BadRequest("Invalid JSON body")

    # ---- session helpers
    def cookie(self, name):
        raw = self.headers.get("Cookie")
        if not raw:
            return None
        try:
            c = SimpleCookie()
            c.load(raw)
            m = c.get(name)
            return m.value if m else None
        except Exception:
            return None

    def current_user(self, auth):
        tok = self.cookie(COOKIE)
        return read_token(tok, auth) if tok else None

    def current_supabase_user(self, auth, include_stats=False):
        raw = self.cookie(supabase_auth.USER_COOKIE)
        if not raw:
            return None, None, None
        return supabase_auth.resolve_request_user(raw, auth.get("secret", ""), include_stats=include_stats)

    def current_supabase_token(self, auth):
        raw = self.cookie(supabase_auth.USER_COOKIE)
        if not raw:
            return None
        sess = supabase_auth.unpack_session_cookie(raw, auth.get("secret", ""))
        return sess.get("access_token") if sess else None

    COOKIE_DOMAIN = "flauncher.site"

    def cookie_domain_attr(self):
        """Attach the cookie to the whole site, not one host.

        flauncher.site 308s to www.flauncher.site, so a session created on one side used to be invisible on the
        other — sign in on www, land on the apex, and every page claimed "sign in first".
        """
        host = (self.headers.get("X-Forwarded-Host") or self.headers.get("Host") or "").split(":")[0].strip().lower()
        if host == self.COOKIE_DOMAIN or host.endswith("." + self.COOKIE_DOMAIN):
            return "; Domain=." + self.COOKIE_DOMAIN
        return ""

    def is_https(self):
        return (self.headers.get("X-Forwarded-Proto") or "").lower() == "https"

    def cookie_header(self, token, max_age=SESSION_DAYS * 86400):
        parts = ["%s=%s" % (COOKIE, token), "Path=/", "HttpOnly", "SameSite=Lax",
                 "Max-Age=%d" % max_age]
        if self.is_https():
            parts.append("Secure")
        return "; ".join(parts) + self.cookie_domain_attr()

    def clear_cookie_header(self):
        parts = ["%s=" % COOKIE, "Path=/", "HttpOnly", "SameSite=Lax", "Max-Age=0"]
        if self.is_https():
            parts.append("Secure")
        return "; ".join(parts) + self.cookie_domain_attr()

    def user_cookie_header(self, session_dict, auth, max_age=supabase_auth.USER_SESSION_DAYS * 86400):
        token = supabase_auth.pack_session_cookie(session_dict, auth.get("secret", ""))
        parts = ["%s=%s" % (supabase_auth.USER_COOKIE, token), "Path=/", "HttpOnly", "SameSite=Lax",
                 "Max-Age=%d" % max_age]
        if self.is_https():
            parts.append("Secure")
        return "; ".join(parts) + self.cookie_domain_attr()

    def clear_user_cookie_header(self):
        parts = ["%s=" % supabase_auth.USER_COOKIE, "Path=/", "HttpOnly", "SameSite=Lax", "Max-Age=0"]
        if self.is_https():
            parts.append("Secure")
        return "; ".join(parts) + self.cookie_domain_attr()

    def redirect(self, location, cookie=None):
        extra = {"Location": location, "Cache-Control": "no-store"}
        if cookie:
            extra["Set-Cookie"] = cookie
        return self.send(302, b"", "text/html; charset=utf-8", extra)

    def page_content(self):
        """The content document plus the approved partner listings it is allowed to show."""
        c = load_content()
        try:
            c["partnersPublic"] = fl_store.partners_public()
        except Exception:
            c["partnersPublic"] = []
        return c

    def login_page(self, auth, user):
        if user:
            return self.redirect(DASH + "/")
        with open(os.path.join(ROOT, "admin", "login.html"), "rb") as fh:
            return self.send(200, fh.read(), "text/html; charset=utf-8", {"Cache-Control": "no-store"})

    def not_found(self):
        try:
            self.send(404, render.not_found(load_content()))
        except Exception:
            self.send(404, "Not found", "text/plain; charset=utf-8")

    # ---- verbs
    def handle(self):
        """Client hangups (broken pipe, reset) are normal on the open internet — not tracebacks."""
        try:
            super().handle()
        except (BrokenPipeError, ConnectionResetError):
            self.close_connection = True

    def do_HEAD(self):
        self.do_GET()

    def handle_one_request(self):
        # One handler instance serves every request on a keep-alive connection, so per-request state has to be reset
        # here or the second request on a connection inherits the first one's bookkeeping.
        self._body_read = False
        self._admin_user_cache = ""
        return BaseHTTPRequestHandler.handle_one_request(self)

    def do_GET(self):
        try:
            self.route_get()
        except Exception:
            traceback.print_exc()
            self.send(500, "Server error", "text/plain; charset=utf-8")

    def _write(self, method):
        try:
            self.route_write(method)
        except BadRequest as exc:
            self.json(exc.code, {"error": exc.message})
        except Exception:
            traceback.print_exc()
            try:
                self.json(500, {"error": "Server error"})
            except Exception:
                pass

    def do_POST(self):
        self._write("POST")

    def do_PUT(self):
        self._write("PUT")

    def do_DELETE(self):
        self._write("DELETE")

    def do_OPTIONS(self):
        self.send(204, b"", "text/plain; charset=utf-8",
                  {"Allow": "GET, HEAD, OPTIONS, POST, PUT, DELETE", "Cache-Control": "no-store"})

    # ---- GET routes
    def route_get(self):
        parsed = urlparse(self.path)
        path = unquote(parsed.path)
        clean = re.sub(r"/+", "/", path)

        if clean in ("/favicon.ico",):
            return self.send(204, b"", "image/x-icon")

        if clean == "/robots.txt":
            return self.send(200, seo.robots_txt(load_content()),
                             "text/plain; charset=utf-8", {"Cache-Control": "public, max-age=3600"})

        if clean in ("/rss.xml", "/feed.xml"):
            return self.send(200, seo.rss_xml(load_content()),
                             "application/rss+xml; charset=utf-8", {"Cache-Control": "public, max-age=900"})

        if clean == "/sitemap.xml":
            return self.send(200, self.sitemap(load_content()),
                             "application/xml; charset=utf-8", {"Cache-Control": "public, max-age=3600"})

        if clean == "/api/health":
            return self.json(200, {"ok": True, "time": time.time()})

        auth = load_auth()
        user = self.admin_user(auth)

        # --- Shared Supabase User Auth session endpoint
        if clean == "/api/auth/session":
            sb_user, refreshed, sb_stats = self.current_supabase_user(auth, include_stats=True)
            extra = {"Cache-Control": "no-store"}
            if refreshed:
                extra["Set-Cookie"] = self.user_cookie_header(refreshed, auth)
            return self.send(
                200,
                json.dumps({
                    "ok": True,
                    "authenticated": bool(sb_user),
                    "profile": sb_user,
                    "stats": sb_stats,
                }, ensure_ascii=False),
                "application/json; charset=utf-8",
                extra,
            )

        # --- the admin login screen (/fasterz/login)
        if clean in (DASH + "/login", DASH + "/login.html"):
            return self.login_page(auth, user)

        if clean == DASH + "/logout":
            return self.redirect(DASH + "/login", self.clear_cookie_header())

        if clean == "/api/session":
            return self.json(200, {
                "authed": bool(user),
                "username": user or None,
                # A generated password (no SITE_ADMIN_PASSWORD set) rather than a shipped default: there is no
                # built-in password any more, so the dashboard warns about "nobody chose this", not "everyone
                # knows this".
                "isGeneratedPassword": bool(user and auth.get("isDefault")),
            })

        # /admin was the dashboard's old address. The dashboard itself lives at /fasterz and only /fasterz is
        # routed; but a bookmark or a typed /admin used to dead-end on a 404, which reads as "there is no admin
        # panel" and is exactly how a submission can look like it went nowhere. Send those old addresses to the
        # real one instead - the guard further down still asks for a session before anything is shown.
        if clean == "/admin" or clean == "/admin/" or clean.startswith("/admin/") or \
                clean in ("/admin.html", "/administrator"):
            return self.send(301, "", "text/plain; charset=utf-8", {"Location": DASH + "/"})

        # Nothing under data/ is ever served as a file: it holds the content document and, on a machine that
        # ran the old build, the password file. The dashboard reads content through /api/content instead.
        # This used to be a `status: 404` rule in vercel.json, which meant a blocked URL produced Vercel's
        # own black error page instead of ours.
        if clean in ("/data", "/api/index.py", "/api/index") or clean.startswith("/data/"):
            return self.not_found()

        # --- the dashboard and its data API need an admin session; /admin no longer exists
        # Two exceptions: the stylesheet and the script every dashboard screen loads. They are inert (no
        # data, no secrets) and the browser asks for them before it has a session - `admin/` is no longer a
        # static build, so if the guard caught them the dashboard would arrive unstyled and dead.
        if is_dash(clean) and not user and clean not in (DASH + "/app.css", DASH + "/app.js"):
            return self.redirect(DASH + "/login")

        if clean.startswith("/api/") and not user and clean not in PUBLIC_API:
            return self.json(401, {"error": "Not signed in", "login": DASH + "/login"})

        if clean == "/api/account/overview":
            tok = self.current_supabase_token(auth)
            if not tok:
                return self.json(401, {"ok": False, "error": "sign in first", "login": "/login?next=/account"})
            data = fl_store.account_overview(tok)
            if not data:
                return self.json(502, {"ok": False, "error": "the account service did not answer"})
            return self.json(200, data)

        if clean == "/api/content":
            # The dashboard's own read: always live, so an editor never sees its own save disappear.
            fl_store.forget_read_cache("content")
            return self.json(200, load_content())

        if clean == "/api/schema":
            return self.json(200, {"schema": SCHEMA})

        if clean == "/api/backup":
            prev = get_prev()
            if not prev:
                return self.json(404, {"error": "No previous version yet"})
            return self.json(200, prev)

        # The two dashboard queues. Reads only, and only after route_get's own guard has already refused anyone
        # without a dashboard session; the writes for these live in route_write.
        if clean == "/api/admin/partners":
            return self.json(200, fl_store.admin_partner_applications())

        if clean == "/api/admin/tickets":
            return self.json(200, fl_store.admin_support_tickets())

        if clean == DASH:
            return self.send(301, "", "text/html", {"Location": DASH + "/"})

        # Resolve optional shared Supabase user for public & account pages
        sb_user, sb_refreshed, _ = self.current_supabase_user(auth, include_stats=False)
        if sb_refreshed:
            extra_hdrs = {"Set-Cookie": self.user_cookie_header(sb_refreshed, auth)}
        elif not sb_user and self.cookie(supabase_auth.USER_COOKIE):
            # A session cookie the server cannot use (expired, or signed with a secret this deployment no longer
            # has) used to sit in the browser for 14 days, so every page said "sign in first" to somebody who
            # had just signed in. Expire it and let them sign in again.
            extra_hdrs = {"Set-Cookie": self.clear_user_cookie_header()}
        else:
            extra_hdrs = None

        # Anonymous visitors all get byte-identical HTML, so let the CDN answer them: one minute fresh, then
        # ten minutes of stale-while-revalidate while the function rebuilds it in the background. Anyone signed
        # in — Supabase member or dashboard admin — or with a token just refreshed gets no-store, so nothing
        # private is ever shared. (load_auth() is always a truthy dict, so it cannot be the test.)
        # Every page differs by who is signed in - the header alone shows it - so nothing here is publicly
        # cacheable. A CDN copy of the anonymous page is exactly what made a signed-in visitor see "Sign in
        # first" (or "Sign in to buy") on a page that had just been built for them.
        page_cache = {"Cache-Control": "no-store"}

        # ----- Shared Supabase Auth & Account routes
        qs = parse_qs(parsed.query)
        next_param = (qs.get("next") or ["/account"])[0]
        if not next_param.startswith("/") or next_param.startswith("//"):
            next_param = "/account"

        if clean in ("/login", "/login/"):
            if sb_user:
                return self.redirect(next_param)
            return self.send(200, render.auth_login(load_content(), next_param), extra={"Cache-Control": "no-store"})

        if clean in ("/signup", "/signup/", "/register", "/register/"):
            if sb_user:
                return self.redirect(next_param)
            return self.send(200, render.auth_signup(load_content(), next_param), extra={"Cache-Control": "no-store"})

        if clean in ("/forgot-password", "/forgot-password/"):
            return self.send(200, render.auth_forgot_password(load_content()), extra={"Cache-Control": "no-store"})

        if clean in ("/reset-password", "/reset-password/"):
            return self.send(200, render.auth_reset_password(load_content(), user=sb_user), extra={"Cache-Control": "no-store"})

        if clean in ("/logout", "/logout/"):
            tok = self.current_supabase_token(auth)
            if tok:
                supabase_auth.logout_user(tok)
            return self.redirect("/login", self.clear_user_cookie_header())

        if clean in ("/fplus", "/fplus/", "/premium", "/premium/"):
            tok = self.current_supabase_token(auth)
            status = fl_store.fplus_status(tok) if tok else None
            return self.send(200, render.fplus_page(load_content(), user=sb_user, status=status,
                                                    plans=fl_store.tiers()),
                             extra=page_cache)

        if clean in ("/fplus/success", "/fplus/success/"):
            return self.send(200, render.fplus_success(load_content(), user=sb_user),
                             extra={"Cache-Control": "no-store"})

        if clean in ("/store", "/store/"):
            tok = self.current_supabase_token(auth)
            overview = fl_store.account_overview(tok) if tok else None
            state = {}
            if isinstance(overview, dict):
                state = {"owned": (overview.get("store") or {}).get("owned") or [],
                         "equipped": (overview.get("store") or {}).get("equipped") or {},
                         "coins": overview.get("coins") or 0}
            return self.send(200, render.store_page(load_content(), user=sb_user,
                                                    items=fl_store.catalogue(), state=state),
                             extra=page_cache)

        if clean in ("/account", "/account/", "/profile", "/profile/"):
            if not sb_user:
                return self.redirect("/login?next=" + clean.rstrip("/"))
            _, _, sb_stats = self.current_supabase_user(auth, include_stats=True)
            hdrs = {"Cache-Control": "no-store"}
            if sb_refreshed:
                hdrs["Set-Cookie"] = self.user_cookie_header(sb_refreshed, auth)
            tok = (sb_refreshed or {}).get("access_token") or self.current_supabase_token(auth)
            overview = fl_store.account_overview(tok) if tok else None
            if isinstance(overview, dict) and isinstance(overview.get("coins"), int):
                sb_user = dict(sb_user or {})
                sb_user["coins"] = overview["coins"]
            return self.send(200, render.account_profile(load_content(), sb_user, stats=sb_stats,
                                                         overview=overview), extra=hdrs)

        # ----- pages
        if clean == "/":
            return self.send(200, render.home(self.page_content(), user=sb_user), extra=page_cache)

        if clean in ("/news", "/news/"):
            return self.send(200, render.news_index(load_content(), user=sb_user), extra=page_cache)

        if clean.startswith("/news/"):
            slug = clean[len("/news/"):].strip("/")
            page = render.news_post(load_content(), slug, user=sb_user)
            if page is None:
                return self.not_found()
            return self.send(200, page, extra=page_cache)

        if clean in ("/partnership", "/partnership/", "/partners", "/partners/", "/partners/apply"):
            return self.send(200, render.partnership_page(self.page_content(), user=sb_user), extra=page_cache)

        if clean in ("/support", "/support/", "/support/ticket", "/support/hub"):
            return self.send(200, render.support_page(load_content(), user=sb_user), extra=page_cache)

        if clean in ("/download", "/download/"):
            return self.send(200, render.download(load_content(), user=sb_user), extra=page_cache)

        info = clean.strip("/")
        if info in ("terms", "privacy", "security"):
            page = render.info_page(load_content(), info, user=sb_user)
            if page is None:
                return self.not_found()
            return self.send(200, page, extra=page_cache)

        # ----- dashboard assets (admin/ folder on disk, addressed at /fasterz/)
        if clean.startswith(DASH + "/"):
            name = clean[len(DASH) + 1:] or "index.html"
            if "/" in name or ".." in name:
                return self.not_found()
            return self.file(os.path.join(ROOT, "admin", name), "no-store")

        # ----- static + uploads
        if clean.startswith("/static/"):
            return self.static_file(os.path.join(ROOT, "static"), clean[len("/static/"):])

        if clean.startswith("/uploads/"):
            return self.static_file(UPLOADS, clean[len("/uploads/"):], inert=True)

        return self.not_found()

    def sitemap(self, c):
        import datetime
        today = datetime.date.today().isoformat()
        pages = [
            ("/", today, "weekly", "1.0"),
            ("/download", today, "weekly", "0.9"),
            ("/fplus", today, "weekly", "0.8"),
            ("/store", today, "weekly", "0.7"),
            ("/news", today, "weekly", "0.8"),
            ("/support", today, "monthly", "0.6"),
            ("/partnership", today, "monthly", "0.6"),
            ("/security", today, "monthly", "0.5"),
            ("/terms", today, "monthly", "0.4"),
            ("/privacy", today, "monthly", "0.4"),
        ]
        for post in c.get("news", {}).get("items", []):
            if post.get("published", True) and post.get("slug"):
                pages.append(("/news/" + post["slug"], post.get("updated") or post.get("date") or today,
                              "monthly", "0.7"))
        return seo.sitemap_xml(c, pages)

    def static_file(self, base, rel, inert=False):
        rel = posixpath.normpath(rel).lstrip("/")
        target = os.path.abspath(os.path.join(base, rel))
        if not target.startswith(os.path.abspath(base) + os.sep):
            return self.not_found()
        if not os.path.isfile(target):
            inline = self.inline_asset(posixpath.join(posixpath.basename(base), rel))
            if inline:
                return inline
        return self.file(target, inert=inert)

    def inline_asset(self, key):
        """Serve an asset that travels inside the deployment as base64 (see inline_assets.py).

        Only reached when the file is not on disk, so a normal checkout is unaffected.
        """
        try:
            import inline_assets
            blob = inline_assets.ASSETS.get(key)
        except Exception:
            return None
        if blob is None:
            return None
        body = base64.b64decode(blob)
        ctype = mimetypes.guess_type(key)[0] or "application/octet-stream"
        return self.send(200, body, ctype, {"Cache-Control": "public, max-age=86400"})

    # ---- write routes
    def route_write(self, method):
        parsed = urlparse(self.path)
        path = re.sub(r"/+", "/", unquote(parsed.path))

        auth = load_auth()

        # ----- Shared Supabase Auth JSON APIs
        if method == "POST" and path == "/api/auth/signup":
            return self.do_supabase_signup(auth)

        if method == "POST" and path == "/api/auth/login":
            return self.do_supabase_login(auth)

        if method == "POST" and path == "/api/auth/logout":
            tok = self.current_supabase_token(auth)
            if tok:
                supabase_auth.logout_user(tok)
            return self.send(
                200,
                json.dumps({"ok": True}),
                "application/json; charset=utf-8",
                {"Set-Cookie": self.clear_user_cookie_header(), "Cache-Control": "no-store"},
            )

        if method == "POST" and path in ("/api/partnership/apply", "/api/partners/apply"):
            body = self.read_json() or {}
            tok = self.current_supabase_token(auth)
            res = fl_store.submit_partner_application(body, token=tok)
            # A short reference the applicant can quote. It is derived from the row id, so it only exists when a
            # row really was written - the page shows it as the receipt.
            if res.get("ok"):
                res["reference"] = "PA-" + str(res.get("id") or "").replace("-", "")[:6].upper()
                print("[partnership] stored %s (%s) for %s" % (res["reference"], res.get("id"),
                                                               body.get("server_name") or "?"), flush=True)
            else:
                print("[partnership] rejected: %s" % (res.get("message"),), flush=True)
            return self.json(200 if res.get("ok") else 400, res)

        if method == "POST" and path in ("/api/support/ticket", "/api/support/tickets"):
            body = self.read_json() or {}
            tok = self.current_supabase_token(auth)
            res = fl_store.submit_support_ticket(body, token=tok)
            if res.get("ok"):
                print("[support] stored %s (%s) category=%s" % (res.get("ticket"), res.get("id"),
                                                                body.get("category")), flush=True)
            else:
                print("[support] rejected: %s" % (res.get("message"),), flush=True)
            return self.json(200 if res.get("ok") else 400, res)

        if method == "POST" and path == "/api/auth/profile":
            return self.do_supabase_profile_update(auth)

        if method == "POST" and path == "/api/auth/forgot-password":
            body = self.read_json() or {}
            res = supabase_auth.request_password_reset(body.get("email"), body.get("redirectTo"))
            return self.json(200 if res.get("ok") else 400, res)

        if method == "POST" and path == "/api/auth/reset-password":
            return self.do_supabase_reset_password(auth)

        if method == "POST" and path == "/api/auth/resend-verification":
            body = self.read_json() or {}
            res = supabase_auth.resend_verification_email(body.get("email"))
            return self.json(200 if res.get("ok") else 400, res)

        # ----- Admin CMS dashboard write routes (/fasterz)
        if method == "POST" and path == "/api/login":
            return self.do_login(auth)

        if method == "POST" and path in ("/api/logout", DASH + "/logout"):
            return self.send(200, json.dumps({"ok": True}), "application/json; charset=utf-8",
                             {"Set-Cookie": self.clear_cookie_header(), "Cache-Control": "no-store"})

        if not self.admin_user(auth) and path not in PUBLIC_API:
            try:
                self.read_json()
            except Exception:
                self.close_connection = True
            return self.json(401, {"error": "Not signed in", "login": DASH + "/login"})

        if path == "/api/admin/partners" and method == "GET":
            return self.json(200, fl_store.admin_partner_applications())

        if path.startswith("/api/admin/partners/") and method == "POST":
            row_id = path.rsplit("/", 1)[-1]
            body = self.read_json() or {}
            res = fl_store.admin_update_partner(row_id, body)
            return self.json(200 if res.get("ok") else 400, res)

        if path == "/api/admin/tickets" and method == "GET":
            return self.json(200, fl_store.admin_support_tickets())

        if path.startswith("/api/admin/tickets/") and method == "POST":
            row_id = path.rsplit("/", 1)[-1]
            body = self.read_json() or {}
            res = fl_store.admin_update_ticket(row_id, body)
            return self.json(200 if res.get("ok") else 400, res)

        if method == "POST" and path == "/api/account":
            return self.do_account(auth)

        if method == "POST" and path == "/api/fplus/checkout":
            tok = self.current_supabase_token(auth)
            if not tok:
                return self.json(401, {"ok": False, "error": "sign in first", "login": "/login?next=/fplus"})
            body = self.read_json() or {}
            data, err = fl_store.start_fplus_checkout(tok, tier=body.get("tier"))
            if not data:
                return self.json(502, {"ok": False, "error": err or "the payment service did not answer"})
            return self.json(200, data)

        if method == "POST" and path == "/api/store/buy":
            tok = self.current_supabase_token(auth)
            if not tok:
                return self.json(401, {"ok": False, "error": "sign in first", "login": "/store"})
            body = self.read_json() or {}
            item_id = str(body.get("item_id") or "").strip()
            if not item_id:
                return self.json(400, {"ok": False, "error": "item_id is required"})
            ok, result = fl_store.buy_with_coins(tok, item_id)
            if not ok:
                return self.json(400, {"ok": False, "error": str(result)})
            return self.json(200, {"ok": True, "result": result})

        if method == "PUT" and path == "/api/content":
            body = self.read_json()
            if not isinstance(body, dict):
                return self.json(400, {"error": "Expected a JSON object"})
            doc = deep_merge(DEFAULTS, body)
            try:
                save_content(doc, token=self.current_supabase_token(auth))
            except IOError as exc:
                # A save that did not land must say so; the dashboard shows this text instead of "Saved".
                return self.json(502, {"error": str(exc)})
            return self.json(200, {"ok": True, "savedAt": time.time()})

        if method == "POST" and path == "/api/upload":
            return self.upload()

        if method == "POST" and path == "/api/reset":
            doc = copy.deepcopy(DEFAULTS)
            save_content(doc, token=self.current_supabase_token(auth))
            return self.json(200, {"ok": True})

        if method == "POST" and path == "/api/restore-backup":
            prev = get_prev()
            if not prev:
                return self.json(400, {"error": "No previous version yet"})
            save_content(deep_merge(DEFAULTS, prev), token=self.current_supabase_token(auth))
            return self.json(200, load_content())

        return self.json(404, {"error": "Unknown endpoint"})

    def do_supabase_signup(self, auth):
        body = self.read_json() or {}
        email = str(body.get("email") or "").strip()
        username = str(body.get("username") or "").strip()
        display_name = str(body.get("displayName") or username).strip()
        password = str(body.get("password") or "")
        confirm = body.get("confirmPassword")
        if confirm is not None and str(confirm) != password:
            return self.json(400, {"ok": False, "code": "PASSWORD_MISMATCH", "message": "Passwords do not match."})

        res = supabase_auth.signup_user(email, password, username, display_name)
        if not res.get("ok"):
            code_status = 202 if res.get("code") == "CONFIRMATION_REQUIRED" else 400
            return self.json(code_status, res)

        sess = res.get("session") or {}
        cookie = self.user_cookie_header(sess, auth)
        return self.send(
            200,
            json.dumps({"ok": True, "code": "SIGNED_UP", "profile": res.get("profile")}, ensure_ascii=False),
            "application/json; charset=utf-8",
            {"Set-Cookie": cookie, "Cache-Control": "no-store"},
        )

    def do_supabase_login(self, auth):
        ip = self.client_address[0]
        if login_blocked(ip):
            return self.json(429, {"ok": False, "code": "RATE_LIMITED", "message": "Too many attempts. Wait a few minutes and try again."})
        body = self.read_json() or {}
        email = str(body.get("email") or "").strip()
        password = str(body.get("password") or "")
        res = supabase_auth.login_user(email, password)
        if not res.get("ok"):
            if res.get("code") == "INVALID_CREDENTIALS":
                note_failure(ip)
            return self.json(401, res)
        clear_failures(ip)
        sess = res.get("session") or {}
        cookie = self.user_cookie_header(sess, auth)
        return self.send(
            200,
            json.dumps({"ok": True, "code": "SIGNED_IN", "profile": res.get("profile")}, ensure_ascii=False),
            "application/json; charset=utf-8",
            {"Set-Cookie": cookie, "Cache-Control": "no-store"},
        )

    def do_supabase_profile_update(self, auth):
        body = self.read_json() or {}
        sb_user, refreshed, _ = self.current_supabase_user(auth, include_stats=False)
        if not sb_user:
            return self.json(401, {"ok": False, "code": "UNAUTHORIZED", "message": "Not signed in.", "login": "/login"})
        tok = (refreshed or {}).get("access_token") or self.current_supabase_token(auth)
        res = supabase_auth.update_user_profile(
            tok,
            username=body.get("username"),
            display_name=body.get("displayName"),
            avatar_url=body.get("avatarUrl"),
        )
        extra = {"Cache-Control": "no-store"}
        if refreshed:
            extra["Set-Cookie"] = self.user_cookie_header(refreshed, auth)
        return self.send(
            200 if res.get("ok") else 400,
            json.dumps(res, ensure_ascii=False),
            "application/json; charset=utf-8",
            extra,
        )

    def do_supabase_reset_password(self, auth):
        body = self.read_json() or {}
        new_pw = str(body.get("newPassword") or "")
        confirm_pw = body.get("confirmPassword")
        if confirm_pw is not None and str(confirm_pw) != new_pw:
            return self.json(400, {"ok": False, "code": "PASSWORD_MISMATCH", "message": "Passwords do not match."})
        tok = str(body.get("accessToken") or "").strip() or self.current_supabase_token(auth)
        if not tok:
            return self.json(401, {"ok": False, "code": "UNAUTHORIZED", "message": "Recovery token or active session required."})
        res = supabase_auth.update_user_password(tok, new_pw)
        return self.json(200 if res.get("ok") else 400, res)

    def do_login(self, auth):
        ip = self.client_address[0]
        if login_blocked(ip):
            return self.json(429, {"error": "Too many attempts. Wait a few minutes and try again."})
        body = self.read_json() or {}
        username = str(body.get("username") or "").strip()
        password = str(body.get("password") or "")
        ok_user = hmac.compare_digest(username.lower(), auth["username"].lower())
        if not (ok_user and check_password(auth, password)):
            note_failure(ip)
            time.sleep(0.35)          # slow brute force down a little
            return self.json(401, {"error": "Wrong username or password."})
        clear_failures(ip)
        token = make_token(auth)
        return self.send(200, json.dumps({"ok": True, "username": auth["username"]}),
                         "application/json; charset=utf-8",
                         {"Set-Cookie": self.cookie_header(token), "Cache-Control": "no-store"})

    def admin_user(self, auth):
        """Who may use the dashboard.

        Two ways in, both deliberate: the dashboard's own cookie (kept so the site works with no database at all),
        and a Supabase account whose profiles.role is 'admin' — the only workable door on a host with a read-only
        filesystem, and the one that keeps a second password file from being the weak link.
        """
        cached = getattr(self, "_admin_user_cache", "")
        if cached:
            return cached
        who = self.current_user(auth)
        if not who:
            try:
                sb_user, refreshed, _ = self.current_supabase_user(auth, include_stats=False)
                tok = (refreshed or {}).get("access_token") or self.current_supabase_token(auth)
                if sb_user and tok and fl_store.is_admin(tok):
                    who = "admin"
            except Exception:
                who = None
        if who:
            self._admin_user_cache = who
        return who

    def do_account(self, auth):
        body = self.read_json() or {}
        current = str(body.get("currentPassword") or "")
        if not check_password(auth, current):
            return self.json(403, {"error": "Your current password is not correct."})

        new_user = str(body.get("username") or auth["username"]).strip()
        new_pass = str(body.get("newPassword") or "")

        if not re.match(r"^[A-Za-z0-9._-]{3,32}$", new_user):
            return self.json(400, {"error": "Username must be 3-32 characters: letters, numbers, dot, dash or underscore."})
        if new_pass and len(new_pass) < 8:
            return self.json(400, {"error": "New password must be at least 8 characters."})

        auth["username"] = new_user
        if new_pass:
            set_password(auth, new_pass)
        save_auth(auth)
        return self.send(200, json.dumps({"ok": True, "username": new_user,
                                          "changedPassword": bool(new_pass)}),
                         "application/json; charset=utf-8",
                         {"Set-Cookie": self.cookie_header(make_token(auth)),
                          "Cache-Control": "no-store"})

    def upload(self):
        try:
            body = self.read_json() or {}
            name = os.path.basename(str(body.get("name") or "upload"))
            data = str(body.get("data") or "")
        except Exception as exc:
            return self.json(400, {"error": str(exc)})

        if "," in data and data.strip().startswith("data:"):
            data = data.split(",", 1)[1]
        if not data:
            return self.json(400, {"error": "No image data"})

        try:
            raw = base64.b64decode(data, validate=False)
        except Exception:
            return self.json(400, {"error": "Bad base64"})
        if len(raw) > MAX_UPLOAD:
            return self.json(400, {"error": "Image too large (max 12 MB)"})

        ext = os.path.splitext(name)[1].lower()
        if ext not in (".png", ".jpg", ".jpeg", ".webp", ".gif", ".avif"):
            ext = ".png"
        stem = re.sub(r"[^a-z0-9-]+", "-", os.path.splitext(name)[0].lower()).strip("-")[:48] or "image"
        fname = "%s-%s%s" % (stem, base64.b16encode(os.urandom(4)).decode().lower(), ext)
        if fl_store.content_db_enabled():
            # Serverless hosts have no writable uploads directory, and a file written next to the code is not part
            # of the next deployment anyway. Bytes go to Storage, metadata to site_assets.
            ctype = {"png": "image/png", "jpg": "image/jpeg", "jpeg": "image/jpeg", "webp": "image/webp",
                     "gif": "image/gif", "avif": "image/avif"}.get(ext.lstrip("."), "application/octet-stream")
            url, err = fl_store.upload_asset(fname, raw, ctype, token=self.current_supabase_token(auth))
            if url:
                return self.json(200, {"path": url, "size": len(raw)})
            return self.json(502, {"error": err or "upload failed"})
        os.makedirs(UPLOADS, exist_ok=True)
        with open(os.path.join(UPLOADS, fname), "wb") as fh:
            fh.write(raw)
        return self.json(200, {"path": "/uploads/" + fname, "size": len(raw)})


def main():
    port = int(sys.argv[1]) if len(sys.argv) > 1 else int(os.environ.get("PORT", 8000))
    os.makedirs(UPLOADS, exist_ok=True)
    load_content()
    httpd = ThreadingHTTPServer(("0.0.0.0", port), Handler)
    print(f"F Launcher running on http://0.0.0.0:{port}  (dashboard at " + DASH + ")", flush=True)
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\nbye")
    finally:
        httpd.server_close()


if __name__ == "__main__":
    main()
