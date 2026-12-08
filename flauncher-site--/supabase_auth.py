"""
Shared Supabase Authentication & Profile client for F Launcher Website.

Connects to the exact same Supabase project (`hdykkapxsbtbcogkvzaf`) as the
F Launcher Windows Electron desktop application using only Python's standard
library and the public Supabase URL + publishable/anon key.
"""
import base64
import hashlib
import hmac
import json
import os
import re
import time
import urllib.error
import urllib.parse
import urllib.request

DEFAULT_SUPABASE_URL = "https://hdykkapxsbtbcogkvzaf.supabase.co"
DEFAULT_SUPABASE_ANON_KEY = "sb_publishable_RU_ubR8YbMetWt5OpCC24g_bU-27GTL"

USER_COOKIE = "fl_user_session"
USER_SESSION_DAYS = 14

EMAIL_RE = re.compile(r"^[^\s@]+@[^\s@]+\.[^\s@]+$")
USERNAME_RE = re.compile(r"^[A-Za-z0-9_.-]{3,24}$")


def get_supabase_config():
    url = os.environ.get("SUPABASE_URL", DEFAULT_SUPABASE_URL).strip().rstrip("/")
    key = os.environ.get("SUPABASE_ANON_KEY", DEFAULT_SUPABASE_ANON_KEY).strip()
    return url, key


def validate_email(email):
    clean = str(email or "").strip()
    if not clean:
        return "Email address is required."
    if not EMAIL_RE.match(clean):
        return "Please enter a valid email address."
    return None


def validate_username(username):
    clean = str(username or "").strip()
    if not clean:
        return "Username is required."
    if len(clean) < 3 or len(clean) > 24:
        return "Username must be between 3 and 24 characters."
    if not USERNAME_RE.match(clean):
        return "Username may only contain letters, numbers, underscores (_), dots (.), and hyphens (-)."
    return None


def validate_password(password):
    pw = str(password or "")
    if not pw:
        return "Password is required."
    if len(pw) < 8:
        return "Password must be at least 8 characters long."
    return None


def _supabase_request(method, path, payload=None, access_token=None, timeout=12):
    base_url, anon_key = get_supabase_config()
    url = base_url + path
    headers = {
        "apikey": anon_key,
        "Accept": "application/json",
        "User-Agent": "FLauncher-Website/1.3.5",
    }
    if access_token:
        headers["Authorization"] = f"Bearer {access_token}"
    else:
        headers["Authorization"] = f"Bearer {anon_key}"

    data_bytes = None
    if payload is not None:
        headers["Content-Type"] = "application/json"
        data_bytes = json.dumps(payload).encode("utf-8")

    req = urllib.request.Request(url, data=data_bytes, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            raw = resp.read().decode("utf-8", errors="replace")
            if not raw.strip():
                return resp.status, {}
            try:
                return resp.status, json.loads(raw)
            except json.JSONDecodeError:
                return resp.status, {"raw": raw}
    except urllib.error.HTTPError as exc:
        raw = ""
        try:
            raw = exc.read().decode("utf-8", errors="replace")
        except Exception:
            pass
        try:
            parsed = json.loads(raw) if raw.strip() else {}
        except json.JSONDecodeError:
            parsed = {"message": raw or str(exc)}
        return exc.code, parsed
    except Exception as exc:
        return 503, {"error": "network_error", "message": f"Could not reach authentication server: {exc}"}


def _extract_error_message(body, fallback="Authentication request failed."):
    if not isinstance(body, dict):
        return fallback
    return str(
        body.get("msg")
        or body.get("message")
        or body.get("error_description")
        or body.get("error")
        or fallback
    )


def check_username_available(username, access_token=None):
    u_err = validate_username(username)
    if u_err:
        return {"ok": False, "available": False, "code": "INVALID_USERNAME", "message": u_err}

    clean = str(username).strip()
    status, data = _supabase_request(
        "POST",
        "/rest/v1/rpc/check_username_available",
        {"p_username": clean},
        access_token=access_token,
    )
    if status >= 400 or not isinstance(data, dict):
        return {
            "ok": False,
            "available": False,
            "code": "RPC_FAILED",
            "message": _extract_error_message(data, "Could not verify username availability."),
        }
    if not data.get("ok") and data.get("code") == "INVALID_USERNAME":
        return {"ok": False, "available": False, "code": "INVALID_USERNAME", "message": data.get("message", "Invalid username.")}
    if not data.get("available"):
        return {
            "ok": False,
            "available": False,
            "code": "USERNAME_TAKEN",
            "message": data.get("message", "That username is already taken."),
        }
    return {"ok": True, "available": True, "code": "AVAILABLE", "username": clean}


def get_own_profile(access_token):
    if not access_token:
        return {"ok": False, "code": "UNAUTHORIZED", "message": "Not signed in."}

    status, data = _supabase_request(
        "POST",
        "/rest/v1/rpc/get_own_profile",
        {},
        access_token=access_token,
    )
    if status >= 400 or not isinstance(data, dict) or not data.get("ok"):
        return {
            "ok": False,
            "code": (data.get("code") if isinstance(data, dict) else None) or "PROFILE_FETCH_FAILED",
            "message": _extract_error_message(data, "Could not load user profile."),
        }
    return {"ok": True, "profile": data.get("profile") or {}}


def get_catalogue_stats(access_token=None):
    status, data = _supabase_request(
        "POST",
        "/rest/v1/rpc/catalogue_stats",
        {},
        access_token=access_token,
    )
    if status >= 400 or not isinstance(data, dict):
        return {"total": 44, "free": 3, "premium": 41, "owned": 0, "equipped": 0}
    return data


def register_profile(access_token, username, email=None, display_name=None, avatar_url=None):
    status, data = _supabase_request(
        "POST",
        "/rest/v1/rpc/register_profile",
        {
            "p_username": str(username or "").strip(),
            "p_email": str(email or "").strip() or None,
            "p_display_name": str(display_name or "").strip() or None,
            "p_avatar_url": str(avatar_url or "").strip() or None,
        },
        access_token=access_token,
    )
    if status >= 400 or not isinstance(data, dict) or not data.get("ok"):
        return {
            "ok": False,
            "code": (data.get("code") if isinstance(data, dict) else None) or "REGISTER_FAILED",
            "message": _extract_error_message(data, "Could not register profile."),
        }
    return {"ok": True, "username": data.get("username"), "profile": data.get("profile")}


def signup_user(email, password, username, display_name=None):
    e_err = validate_email(email)
    if e_err:
        return {"ok": False, "code": "INVALID_EMAIL", "message": e_err}

    u_err = validate_username(username)
    if u_err:
        return {"ok": False, "code": "INVALID_USERNAME", "message": u_err}

    p_err = validate_password(password)
    if p_err:
        return {"ok": False, "code": "WEAK_PASSWORD", "message": p_err}

    clean_email = str(email).strip().lower()
    clean_user = str(username).strip()
    clean_display = str(display_name or clean_user).strip() or clean_user

    # 1. Check username availability first so we never create an auth user with a duplicate username
    avail = check_username_available(clean_user)
    if not avail.get("ok"):
        return avail

    # 2. Call Supabase Auth signup with user_metadata
    status, data = _supabase_request(
        "POST",
        "/auth/v1/signup",
        {
            "email": clean_email,
            "password": password,
            "data": {
                "username": clean_user,
                "display_name": clean_display,
            },
        },
    )

    if status >= 400:
        msg = _extract_error_message(data, "Could not create account.")
        if re.search(r"already registered|already exists", msg, re.I):
            return {"ok": False, "code": "EMAIL_TAKEN", "message": "An account with this email address already exists."}
        if re.search(r"sending confirmation email|rate limit|over_email_send_rate_limit", msg, re.I):
            return {
                "ok": False,
                "code": "CONFIRMATION_REQUIRED",
                "message": (
                    "Email confirmation is required on this Supabase project, and the built-in mailer "
                    f"could not dispatch the confirmation email ({msg}). Configure custom SMTP or enable auto-confirm in Supabase Auth."
                ),
            }
        return {"ok": False, "code": "SIGNUP_FAILED", "message": msg}

    # Check obfuscated duplicate user (identities == []) when confirmation is enabled
    user_obj = data.get("user") if isinstance(data.get("user"), dict) else data
    identities = user_obj.get("identities") if isinstance(user_obj, dict) else None
    if isinstance(identities, list) and len(identities) == 0:
        return {
            "ok": False,
            "code": "EMAIL_TAKEN",
            "message": "An account with this email address already exists. Please sign in or reset your password.",
        }

    access_token = data.get("access_token")
    refresh_token = data.get("refresh_token")
    expires_at = data.get("expires_at") or (int(time.time()) + int(data.get("expires_in") or 3600))

    # State B: Email confirmation required (no session returned yet)
    if not access_token:
        return {
            "ok": False,
            "code": "CONFIRMATION_REQUIRED",
            "message": (
                f"Account created for {clean_user} ({clean_email}). Please check your email and click the confirmation "
                "link before signing in. (If no email arrives, custom SMTP may not be configured on the Supabase project yet.)"
            ),
        }

    # State A: Auto-confirm enabled (session returned immediately)
    reg = register_profile(access_token, clean_user, clean_email, clean_display)
    if not reg.get("ok"):
        return reg

    prof = reg.get("profile") or get_own_profile(access_token).get("profile") or {}
    return {
        "ok": True,
        "code": "SIGNED_UP",
        "session": {
            "access_token": access_token,
            "refresh_token": refresh_token,
            "expires_at": int(expires_at),
        },
        "profile": prof,
    }


def login_user(email, password):
    e_err = validate_email(email)
    if e_err:
        return {"ok": False, "code": "INVALID_EMAIL", "message": e_err}
    if not password:
        return {"ok": False, "code": "INVALID_PASSWORD", "message": "Password is required."}

    clean_email = str(email).strip().lower()
    status, data = _supabase_request(
        "POST",
        "/auth/v1/token?grant_type=password",
        {
            "email": clean_email,
            "password": password,
        },
    )

    if status >= 400:
        msg = _extract_error_message(data, "Sign in failed.")
        if re.search(r"email not confirmed", msg, re.I):
            return {
                "ok": False,
                "code": "CONFIRMATION_REQUIRED",
                "message": "Your email address has not been confirmed yet. Check your inbox or resend the verification email.",
            }
        if re.search(r"invalid login credentials", msg, re.I):
            return {"ok": False, "code": "INVALID_CREDENTIALS", "message": "Invalid email or password."}
        return {"ok": False, "code": "SIGNIN_FAILED", "message": msg}

    access_token = data.get("access_token")
    refresh_token = data.get("refresh_token")
    expires_at = data.get("expires_at") or (int(time.time()) + int(data.get("expires_in") or 3600))
    if not access_token:
        return {"ok": False, "code": "SIGNIN_FAILED", "message": "Authentication server did not return a session token."}

    prof_res = get_own_profile(access_token)
    prof = prof_res.get("profile") if prof_res.get("ok") else {}
    return {
        "ok": True,
        "code": "SIGNED_IN",
        "session": {
            "access_token": access_token,
            "refresh_token": refresh_token,
            "expires_at": int(expires_at),
        },
        "profile": prof,
    }


def refresh_user_session(refresh_token):
    if not refresh_token:
        return None
    status, data = _supabase_request(
        "POST",
        "/auth/v1/token?grant_type=refresh_token",
        {"refresh_token": refresh_token},
    )
    if status >= 400 or not isinstance(data, dict) or not data.get("access_token"):
        return None
    expires_at = data.get("expires_at") or (int(time.time()) + int(data.get("expires_in") or 3600))
    return {
        "access_token": data["access_token"],
        "refresh_token": data.get("refresh_token") or refresh_token,
        "expires_at": int(expires_at),
    }


def logout_user(access_token):
    if not access_token:
        return
    try:
        _supabase_request("POST", "/rest/v1/rpc/presence_offline", {}, access_token=access_token, timeout=5)
    except Exception:
        pass
    try:
        _supabase_request("POST", "/auth/v1/logout", {}, access_token=access_token, timeout=5)
    except Exception:
        pass


def update_user_profile(access_token, username=None, display_name=None, avatar_url=None):
    if not access_token:
        return {"ok": False, "code": "UNAUTHORIZED", "message": "Sign in to update your profile."}

    if username is not None and str(username).strip() != "":
        u_err = validate_username(username)
        if u_err:
            return {"ok": False, "code": "INVALID_USERNAME", "message": u_err}

    status, data = _supabase_request(
        "POST",
        "/rest/v1/rpc/update_own_profile",
        {
            "p_username": str(username).strip() if username is not None else None,
            "p_display_name": str(display_name).strip() if display_name is not None else None,
            "p_avatar_url": str(avatar_url).strip() if avatar_url is not None else None,
        },
        access_token=access_token,
    )
    if status >= 400 or not isinstance(data, dict) or not data.get("ok"):
        return {
            "ok": False,
            "code": (data.get("code") if isinstance(data, dict) else None) or "PROFILE_UPDATE_FAILED",
            "message": _extract_error_message(data, "Could not update profile."),
        }
    return {
        "ok": True,
        "code": "PROFILE_UPDATED",
        "message": data.get("message", "Profile updated."),
        "profile": data.get("profile") or {},
    }


def update_user_password(access_token, new_password):
    if not access_token:
        return {"ok": False, "code": "UNAUTHORIZED", "message": "Valid session or recovery token required."}
    p_err = validate_password(new_password)
    if p_err:
        return {"ok": False, "code": "WEAK_PASSWORD", "message": p_err}

    status, data = _supabase_request(
        "PUT",
        "/auth/v1/user",
        {"password": new_password},
        access_token=access_token,
    )
    if status >= 400:
        return {
            "ok": False,
            "code": "PASSWORD_UPDATE_FAILED",
            "message": _extract_error_message(data, "Could not update password."),
        }
    return {
        "ok": True,
        "code": "PASSWORD_UPDATED",
        "message": "Your password has been updated across F Launcher and the website.",
    }


def request_password_reset(email, redirect_to=None):
    e_err = validate_email(email)
    if e_err:
        return {"ok": False, "code": "INVALID_EMAIL", "message": e_err}

    clean_email = str(email).strip().lower()
    path = "/auth/v1/recover"
    if redirect_to:
        path += "?" + urllib.parse.urlencode({"redirect_to": redirect_to})

    status, data = _supabase_request("POST", path, {"email": clean_email})
    if status >= 400:
        msg = _extract_error_message(data, "Could not request password reset.")
        if re.search(r"rate limit|over_email_send_rate_limit|sending recovery email", msg, re.I):
            return {
                "ok": False,
                "code": "SMTP_OR_RATE_LIMIT",
                "message": (
                    f"Supabase could not send the recovery email ({msg}). "
                    "Custom SMTP may need to be configured in Supabase Auth."
                ),
            }
        return {"ok": False, "code": "RESET_FAILED", "message": msg}

    return {
        "ok": True,
        "code": "RESET_REQUESTED",
        "message": (
            "If an account exists for that email address, a password reset link has been requested via Supabase Auth. "
            "(Note: email delivery requires SMTP or an authorized project address if custom SMTP is not yet configured.)"
        ),
    }


def resend_verification_email(email):
    e_err = validate_email(email)
    if e_err:
        return {"ok": False, "code": "INVALID_EMAIL", "message": e_err}

    clean_email = str(email).strip().lower()
    status, data = _supabase_request(
        "POST",
        "/auth/v1/resend",
        {"type": "signup", "email": clean_email},
    )
    if status >= 400:
        msg = _extract_error_message(data, "Could not resend verification email.")
        return {
            "ok": False,
            "code": "RESEND_FAILED",
            "message": f"{msg} (Check that custom SMTP is configured on the Supabase project.)",
        }
    return {
        "ok": True,
        "code": "RESEND_SENT",
        "message": f"Verification email requested for {clean_email}. Check your inbox (if custom SMTP is configured).",
    }


# ---------------------------------------------------------------------------
# Signed HttpOnly Cookie Helpers for Website User Sessions
# ---------------------------------------------------------------------------
def pack_session_cookie(session_dict, secret_hex):
    payload_bytes = json.dumps(
        {
            "at": session_dict.get("access_token"),
            "rt": session_dict.get("refresh_token"),
            "exp": int(session_dict.get("expires_at") or (time.time() + 3600)),
        },
        separators=(",", ":"),
    ).encode("utf-8")
    b64 = base64.urlsafe_b64encode(payload_bytes).decode("ascii").rstrip("=")
    sig = hmac.new(secret_hex.encode("utf-8"), b64.encode("ascii"), hashlib.sha256).hexdigest()
    return f"{b64}.{sig}"


def unpack_session_cookie(cookie_val, secret_hex):
    if not cookie_val or "." not in cookie_val:
        return None
    try:
        b64, sig = cookie_val.rsplit(".", 1)
        expected = hmac.new(secret_hex.encode("utf-8"), b64.encode("ascii"), hashlib.sha256).hexdigest()
        if not hmac.compare_digest(sig, expected):
            return None
        pad = "=" * ((4 - len(b64) % 4) % 4)
        raw = base64.urlsafe_b64decode((b64 + pad).encode("ascii"))
        obj = json.loads(raw.decode("utf-8"))
        if not isinstance(obj, dict) or not obj.get("at"):
            return None
        return {
            "access_token": obj.get("at"),
            "refresh_token": obj.get("rt"),
            "expires_at": int(obj.get("exp") or 0),
        }
    except Exception:
        return None


def resolve_request_user(cookie_val, secret_hex, include_stats=False):
    """
    Validates the user's session cookie, refreshes the Supabase token if near expiry,
    and returns (profile_dict_or_None, refreshed_session_dict_or_None, stats_or_None).
    """
    sess = unpack_session_cookie(cookie_val, secret_hex)
    if not sess:
        return None, None, None

    refreshed = None
    now = int(time.time())
    if sess.get("expires_at", 0) <= now + 60 and sess.get("refresh_token"):
        new_sess = refresh_user_session(sess["refresh_token"])
        if new_sess:
            sess = new_sess
            refreshed = new_sess

    prof_res = get_own_profile(sess["access_token"])
    if not prof_res.get("ok") and sess.get("refresh_token") and not refreshed:
        new_sess = refresh_user_session(sess["refresh_token"])
        if new_sess:
            sess = new_sess
            refreshed = new_sess
            prof_res = get_own_profile(sess["access_token"])

    if not prof_res.get("ok"):
        return None, None, None

    stats = get_catalogue_stats(sess["access_token"]) if include_stats else None
    return prof_res.get("profile"), refreshed, stats
