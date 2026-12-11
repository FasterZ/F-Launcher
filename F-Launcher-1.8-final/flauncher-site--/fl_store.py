"""
The website's single link to the one backend.

Everything the site needs that is not a static file lives here: the content document, uploaded images, the signed-in
player's account summary, the store catalogue, coin purchases and the F+ crypto checkout.

Two rules that keep this honest:

  1. The *service role* key is used only for content and uploads, and only on the server. It never reaches a
     browser: no template here renders it, and nothing returns it in a response.
  2. Anything that belongs to a player is done with that player's own access token, so Postgres decides what they
     may read or buy (RLS + SECURITY DEFINER functions). The site server is not a privilege escalator: a bug here
     cannot grant an entitlement, because the code path that grants one does not exist in this file.

If the Supabase environment is absent the site still runs — content falls back to data/site.json and the store
pages explain that accounts are offline. A website that refuses to boot because a key is missing is worse than one
that says so.
"""
import json
import os
import re
import threading
import time
import urllib.error
import urllib.parse
import urllib.request

DEFAULT_TIMEOUT = 12
UPLOAD_BUCKET = "site-uploads"
_PUBLIC_URL_CACHE = {}

# --------------------------------------------------------------------------- short-lived read cache
#
# Every page render used to ask Supabase for the content row (280-550 ms), the store catalogue
# (~200 ms) and the cosmetics table (~200-400 ms) before it could put a byte on the wire. Those three
# reads are the same for every visitor and only change when an editor saves, so they are memoised per
# process for a few seconds. Writes call forget_read_cache(), so a save is visible on the next request
# on the instance that took it, and within the TTL everywhere else.
_READ_CACHE = {}
_READ_LOCK = threading.Lock()

CACHE_CONTENT = 30.0
CACHE_CATALOGUE = 60.0
CACHE_TIERS = 60.0


def _cached_read(name, ttl, producer):
    now = time.time()
    with _READ_LOCK:
        hit = _READ_CACHE.get(name)
    if hit is not None and (now - hit[0]) < ttl:
        return hit[1]
    value = producer()
    with _READ_LOCK:
        _READ_CACHE[name] = (time.time(), value)
    return value


def forget_read_cache(*names):
    """Drop memoised reads. No arguments = everything (used by every write path)."""
    with _READ_LOCK:
        if not names:
            _READ_CACHE.clear()
        else:
            for name in names:
                _READ_CACHE.pop(name, None)


# --------------------------------------------------------------------------- configuration

def _env(name, default=""):
    return (os.environ.get(name) or default).strip()


def supabase_url():
    return _env("SUPABASE_URL", "https://hdykkapxsbtbcogkvzaf.supabase.co").rstrip("/")


def anon_key():
    return _env("SUPABASE_ANON_KEY", "sb_publishable_RU_ubR8YbMetWt5OpCC24g_bU-27GTL")


def service_key():
    return _env("SUPABASE_SERVICE_ROLE_KEY")


def payments_base():
    """Where the payment API lives (the Vercel deployment of server/api)."""
    return _env("PAYMENTS_BASE_URL").rstrip("/")


def accounts_enabled():
    return bool(anon_key())


def content_db_enabled():
    """Can the content document live in Postgres?

    Reading only needs the publishable key, because `site_content` is readable by everyone. Writing needs either
    the service role or a signed-in admin's token, which is why the write functions take an optional token.
    Requiring a service key here would have left a Vercel deployment whose dashboard could never save anything.
    """
    return bool(supabase_url() and (service_key() or anon_key()))


def read_key():
    """Whichever key can read public rows: the service role when present, else the publishable key."""
    return service_key() or anon_key()


def write_credential(token=None):
    """Returns (apikey, bearer) for a write, or (None, None) when this deployment cannot write at all."""
    key = service_key()
    if key:
        return key, key
    if token:
        return anon_key(), token
    return None, None


# --------------------------------------------------------------------------- low level

def _request(method, path, payload=None, token=None, key=None, timeout=DEFAULT_TIMEOUT, raw=None,
             content_type="application/json", extra_headers=None):
    url = supabase_url() + path
    headers = {"apikey": key or anon_key()}
    if token:
        headers["authorization"] = "Bearer " + token
    elif key:
        headers["authorization"] = "Bearer " + key
    body = None
    if raw is not None:
        body = raw
        headers["content-type"] = content_type
    elif payload is not None:
        body = json.dumps(payload).encode("utf-8")
        headers["content-type"] = "application/json"
    headers.update(extra_headers or {})

    req = urllib.request.Request(url, data=body, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            text = resp.read().decode("utf-8", "replace")
            return resp.status, (json.loads(text) if text.strip() else None)
    except urllib.error.HTTPError as exc:
        text = exc.read().decode("utf-8", "replace")
        try:
            parsed = json.loads(text)
        except Exception:
            parsed = {"message": text[:400]}
        return exc.code, parsed
    except Exception as exc:  # DNS, TLS, timeout — the caller decides whether that is fatal
        return 0, {"message": "%s: %s" % (type(exc).__name__, exc)}


def _service_headers():
    key = service_key()
    return {"apikey": key, "authorization": "Bearer " + key}


# --------------------------------------------------------------------------- content document

def load_content():
    """The site's content row, or None when it is not configured / unreachable.

    Reading uses the publishable key when no service key is present: `site_content` is world-readable by design,
    so a deployment without the master key can still render the site from the database.
    """
    if not content_db_enabled():
        return None

    def fetch():
        status, data = _request("GET", "/rest/v1/site_content?id=eq.1&select=body", key=read_key())
        if status != 200:
            return None
        if isinstance(data, list) and data:
            row = data[0] or {}
            body = row.get("body")
            if isinstance(body, dict):
                return body
        return None

    return _cached_read("content", CACHE_CONTENT, fetch)


def seed_content(doc, token=None):
    """Insert the shipped defaults, but only if the row does not exist yet."""
    key, bearer = write_credential(token)
    if not key:
        return False
    status, _ = _request(
        "POST",
        "/rest/v1/site_content",
        payload={"id": 1, "body": doc},
        key=key,
        token=bearer if bearer != key else None,
        extra_headers={"prefer": "resolution=merge-duplicates,return=minimal"},
    )
    if status in (200, 201, 204):
        forget_read_cache()
    return status in (200, 201, 204)


def save_content(doc, token=None):
    """Store the content document. Returns (ok, message).

    A service key writes directly. Without one, the caller's admin token is used and RLS decides: migration 0016
    allows an authenticated profile with role='admin' to write. The row count is the answer, not the status code —
    an RLS refusal on an UPDATE is HTTP 200 with an empty result, which would otherwise look like "Saved".
    """
    key, bearer = write_credential(token)
    if not key:
        return False, ("content writes need SUPABASE_SERVICE_ROLE_KEY, or a dashboard session signed in with a "
                       "Supabase account whose profile role is admin")
    status, data = _request(
        "PATCH",
        "/rest/v1/site_content?id=eq.1",
        payload={"body": doc},
        key=key,
        token=bearer if bearer != key else None,
        extra_headers={"prefer": "return=representation"},
    )
    if status in (200, 204):
        if status == 204 or (isinstance(data, list) and data):
            forget_read_cache()
            return True, ""          # 204 = no representation asked for; a non-empty list = the row updated
    # No row updated: the row does not exist yet (first save), or RLS refused it.
    if seed_content(doc, token=token):
        return True, ""
    if status in (401, 403):
        return False, "not allowed to write the site content (sign in as an admin)"
    return False, "Supabase said: %s" % (data or status)


def previous_content():
    if not content_db_enabled():
        return None
    status, data = _request("GET", "/rest/v1/site_content?id=eq.1&select=body", key=service_key())
    return data[0].get("body") if isinstance(data, list) and data else None


# --------------------------------------------------------------------------- uploads

SAFE_ASSET_RE = re.compile(r"^[A-Za-z0-9._-]{1,80}$")


def asset_url(name):
    return "%s/storage/v1/object/public/%s/%s" % (supabase_url(), UPLOAD_BUCKET, urllib.parse.quote(name))


def upload_asset(name, data, content_type="application/octet-stream", token=None):
    """Store an uploaded file in Supabase Storage and record it. Returns (url, error)."""
    wkey, wbearer = write_credential(token)
    if not content_db_enabled() or not wkey:
        return None, "storage is not configured for writes"
    safe = os.path.basename(str(name or "")).replace(" ", "-")
    if not SAFE_ASSET_RE.match(safe):
        return None, "unsupported file name"
    url = asset_url(safe)
    status, data = _request(
        "POST",
        "/storage/v1/object/%s/%s" % (UPLOAD_BUCKET, urllib.parse.quote(safe)),
        raw=data,
        key=wkey,
        token=wbearer if wbearer != wkey else None,
        content_type=content_type,
        extra_headers={"x-upsert": "true"},
        timeout=30,
    )
    if status not in (200, 201):
        return None, "storage upload failed: %s" % (data or status)
    _request(
        "POST",
        "/rest/v1/site_assets",
        payload={"name": safe, "content_type": content_type, "bytes": len(data), "public_url": url},
        key=wkey,
        token=wbearer if wbearer != wkey else None,
        extra_headers={"prefer": "resolution=merge-duplicates,return=minimal"},
    )
    return url, None


# --------------------------------------------------------------------------- the player's own data

def account_overview(access_token):
    """One call, every surface: profile, F+, coins, store."""
    if not access_token:
        return None
    status, data = _request("POST", "/rest/v1/rpc/account_overview", payload={}, token=access_token)
    if status == 200 and isinstance(data, dict) and data.get("ok"):
        return data
    # Older projects without account_overview() still work: compose the same answer from the parts.
    if status in (400, 404):
        merged = {"ok": True}
        ok_any = False
        for key, path, payload in (
            ("user", "/rest/v1/rpc/get_own_profile", {}),
            ("fplus", "/rest/v1/rpc/my_fplus", {}),
            ("store", "/rest/v1/rpc/store_state", {}),
        ):
            st, val = _request("POST", path, payload=payload, token=access_token)
            if st == 200:
                ok_any = True
                merged[key] = val
        if ok_any:
            state = merged.get("store") or []
            if isinstance(state, list) and state:
                merged["store"] = {"owned": state[0].get("owned"), "equipped": state[0].get("equipped")}
                merged["coins"] = state[0].get("coins")
            return merged
    return None


def fplus_status(access_token):
    data = account_overview(access_token) or {}
    fplus = data.get("fplus")
    return fplus if isinstance(fplus, dict) else {"active": False}


def is_admin(access_token):
    """Is this token's profile an admin? Uses the SQL helper when it exists, else reads the profile row."""
    if access_token:
        status, data = _request("POST", "/rest/v1/rpc/is_admin", payload={}, token=access_token)
        if status == 200 and isinstance(data, bool):
            return data
    data = account_overview(access_token) or {}
    user = data.get("user") or {}
    if isinstance(user, list) and user:
        user = user[0]
    role = (user.get("role") if isinstance(user, dict) else None) or ""
    return str(role).strip().lower() == "admin"


# --------------------------------------------------------------------------- the store

def catalogue():
    """Public price list. Prices come from the database, never from a form."""
    def fetch():
        status, data = _request("GET", "/rest/v1/store_catalogue?select=item_id,name,category,price_coins,limited&order=category,price_coins.desc")
        if status == 200 and isinstance(data, list):
            return data
        return []
    return _cached_read("catalogue", CACHE_CATALOGUE, fetch)


def cosmetics_catalogue():
    def fetch():
        status, data = _request(
            "GET",
            "/rest/v1/cosmetics?select=id,name,category,rarity,price_coins&available=eq.true&order=category,name",
        )
        return data if status == 200 and isinstance(data, list) else []
    return _cached_read("cosmetics", CACHE_CATALOGUE, fetch)


def buy_with_coins(access_token, item_id):
    """Buy one catalogue item with coins. Returns (ok, result_or_message).

    store_buy() reports a refusal as a row (ok=false, code, message) with HTTP 200, which is the dangerous
    shape: treating the status code as the answer would show "bought" for a purchase that never happened.
    The row is the answer.
    """
    if not access_token:
        return False, "sign in first"
    status, data = _request(
        "POST",
        "/rest/v1/rpc/store_buy",
        # PostgREST matches named arguments to the SQL parameter names, which are p_item / p_equip. Sending
        # "p_item_id" made every purchase fail with "function not found" while looking like a price refusal.
        payload={"p_item": item_id, "p_equip": False},
        token=access_token,
    )
    if status != 200:
        message = data.get("message") if isinstance(data, dict) else None
        return False, message or "the purchase was refused"

    row = data[0] if isinstance(data, list) and data else data
    if not isinstance(row, dict):
        return False, "the store did not answer properly"
    if not row.get("ok"):
        return False, row.get("message") or "the purchase was refused"
    return True, row


# --------------------------------------------------------------------------- payments

def start_fplus_checkout(access_token, tier=None):
    """Ask the payment API for an invoice URL. The price is decided there, not here."""
    base = payments_base()
    if not base:
        return None, "payments are not configured yet (PAYMENTS_BASE_URL)"
    if not access_token:
        return None, "sign in first"
    payload = {"tier": tier} if tier else {}
    req = urllib.request.Request(
        base + "/api/fplus/crypto/checkout",
        data=json.dumps(payload).encode("utf-8"),
        headers={"authorization": "Bearer " + access_token, "content-type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            data = json.loads(resp.read().decode("utf-8", "replace") or "{}")
            if data.get("invoice_url"):
                return data, None
            return None, data.get("error") or "no invoice was created"
    except urllib.error.HTTPError as exc:
        try:
            data = json.loads(exc.read().decode("utf-8", "replace") or "{}")
        except Exception:
            data = {}
        return None, data.get("error") or ("payment API said HTTP %s" % exc.code)
    except Exception as exc:
        return None, "payment API unreachable: %s" % exc


def tiers():
    """The periods on sale, from the payment API when it is configured, otherwise the shipped list."""
    base = payments_base()

    def fetch():
        if base:
            try:
                with urllib.request.urlopen(base + "/api/fplus/tiers", timeout=2) as resp:
                    data = json.loads(resp.read().decode("utf-8", "replace") or "{}")
                    if isinstance(data.get("tiers"), list) and data["tiers"]:
                        return data
            except Exception:
                pass
        return None

    live = _cached_read("tiers", CACHE_TIERS, fetch)
    if live:
        return live
    return {
        "rate_cents_per_month": 299,
        "tiers": [
            {"id": "fplus-1m", "months": 1, "price_cents": 299, "payable": True},
            {"id": "fplus-3m", "months": 3, "price_cents": 899, "payable": True},
            {"id": "fplus-6m", "months": 6, "price_cents": 1699, "payable": True},
            {"id": "fplus-12m", "months": 12, "price_cents": 2999, "payable": True},
        ],
        "payments_ready": False,
    }


# --------------------------------------------------------------------------- partnership & support
#
# Two public forms, two admin queues, one rule: the browser may only *submit*. Applications and tickets are
# written by SECURITY DEFINER functions that validate and rate-limit server-side, and they are read back only
# with the service role after the dashboard session has already been proven — a visitor's own token cannot
# select another applicant's email address.

CACHE_PARTNERS = 60.0


def partners_public():
    """Approved partners, as the public site is allowed to show them (contact only when an admin opted in)."""
    if not supabase_url():
        return []

    def fetch():
        status, data = _request("POST", "/rest/v1/rpc/partners_public", {})
        return data if status < 400 and isinstance(data, list) else []

    return _cached_read("partners", CACHE_PARTNERS, fetch)


def submit_partner_application(payload, token=None):
    if not supabase_url():
        return {"ok": False, "message": "Applications are offline right now. Try again shortly."}
    status, data = _request("POST", "/rest/v1/rpc/submit_partner_application", {"p": payload or {}}, token=token)
    if status >= 400 or not isinstance(data, dict):
        msg = data.get("message") if isinstance(data, dict) else None
        return {"ok": False, "message": msg or "Could not send the application. Try again shortly."}
    return data


def submit_support_ticket(payload, token=None):
    if not supabase_url():
        return {"ok": False, "message": "Tickets are offline right now. Try again shortly."}
    status, data = _request("POST", "/rest/v1/rpc/submit_support_ticket", {"p": payload or {}}, token=token)
    if status >= 400 or not isinstance(data, dict):
        msg = data.get("message") if isinstance(data, dict) else None
        return {"ok": False, "message": msg or "Could not send the ticket. Try again shortly."}
    return data


def _admin_read(path):
    key = service_key()
    if not key:
        return {"ok": False, "rows": [], "message": "The service key is not configured on this deployment."}
    status, data = _request("GET", path, key=key)
    if status >= 400 or not isinstance(data, list):
        return {"ok": False, "rows": [], "message": (data or {}).get("message", "Could not read the queue.")}
    return {"ok": True, "rows": data}


PARTNER_SELECT = ("/rest/v1/partner_applications?select=id,created_at,server_name,server_address,region,"
                  "player_capacity,contact_name,contact_email,contact_discord,website,description,status,"
                  "admin_note,reviewed_at,public_blurb,contact_public&order=created_at.desc&limit=200")
TICKET_SELECT = ("/rest/v1/support_tickets?select=id,created_at,email,category,subject,message,launcher_version,"
                 "status,priority,admin_reply,replied_at&order=created_at.desc&limit=200")


def admin_partner_applications():
    return _admin_read(PARTNER_SELECT)


def admin_support_tickets():
    return _admin_read(TICKET_SELECT)


def _admin_patch(table, row_id, patch):
    key = service_key()
    if not key:
        return {"ok": False, "message": "The service key is not configured on this deployment."}
    if not row_id or not re.fullmatch(r"[0-9a-fA-F-]{8,40}", str(row_id)):
        return {"ok": False, "message": "That id does not look like a row id."}
    path = ("/rest/v1/" + table + "?id=eq." + urllib.parse.quote(str(row_id)) +
            "&select=id,status")
    status, data = _request("PATCH", path, payload=patch, key=key,
                            extra_headers={"prefer": "return=representation"})
    if status >= 400:
        msg = data.get("message") if isinstance(data, dict) else None
        return {"ok": False, "message": msg or "Could not save."}
    forget_read_cache()
    row = data[0] if isinstance(data, list) and data else (data if isinstance(data, dict) else {})
    return {"ok": True, "row": row}


def admin_update_partner(row_id, patch):
    clean = {}
    if "status" in patch:
        st = str(patch.get("status") or "").strip().lower()
        if st not in ("pending", "approved", "rejected"):
            return {"ok": False, "message": "status must be pending, approved or rejected"}
        clean["status"] = st
        if st in ("approved", "rejected"):
            clean["reviewed_at"] = None  # set on the server below
    if "admin_note" in patch:
        clean["admin_note"] = str(patch.get("admin_note") or "")[:2000] or None
    if "public_blurb" in patch:
        clean["public_blurb"] = str(patch.get("public_blurb") or "")[:600] or None
    if "contact_public" in patch:
        clean["contact_public"] = bool(patch.get("contact_public"))
    if not clean:
        return {"ok": False, "message": "Nothing to change."}
    if "reviewed_at" in clean:
        clean["reviewed_at"] = time.strftime("%Y-%m-%dT%H:%M:%S", time.gmtime()) + "Z"
    out = _admin_patch("partner_applications", row_id, clean)
    if out.get("ok"):
        forget_read_cache("partners")
    return out


def admin_update_ticket(row_id, patch):
    clean = {}
    if "status" in patch:
        st = str(patch.get("status") or "").strip().lower()
        if st not in ("open", "in_progress", "resolved", "closed"):
            return {"ok": False, "message": "status must be open, in_progress, resolved or closed"}
        clean["status"] = st
    if "priority" in patch:
        pr = str(patch.get("priority") or "").strip().lower()
        if pr not in ("low", "normal", "high", "urgent"):
            return {"ok": False, "message": "priority must be low, normal, high or urgent"}
        clean["priority"] = pr
    if "admin_reply" in patch:
        reply = str(patch.get("admin_reply") or "")[:4000]
        clean["admin_reply"] = reply or None
        if reply:
            clean["replied_at"] = time.strftime("%Y-%m-%dT%H:%M:%S", time.gmtime()) + "Z"
    if not clean:
        return {"ok": False, "message": "Nothing to change."}
    return _admin_patch("support_tickets", row_id, clean)
