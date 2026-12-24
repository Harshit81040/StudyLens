"""Authentication helpers: Google OAuth 2.0 + instant Guest/Local sign-in."""

from dataclasses import dataclass
import json
import os
import urllib.parse
import urllib.request


GOOGLE_AUTH_URL = "https://accounts.google.com/o/oauth2/v2/auth"
GOOGLE_TOKEN_URL = "https://oauth2.googleapis.com/token"
GOOGLE_USERINFO_URL = "https://www.googleapis.com/oauth2/v2/userinfo"


@dataclass(frozen=True)
class UserProfile:
    """Signed-in user identity."""

    user_id: str
    name: str
    email: str
    avatar_url: str = ""
    provider: str = "guest"


def is_google_oauth_configured() -> bool:
    """Return True if Google OAuth client credentials are set in environment."""
    return bool(
        os.getenv("GOOGLE_CLIENT_ID", "").strip()
        and os.getenv("GOOGLE_CLIENT_SECRET", "").strip()
    )


def get_google_auth_url(redirect_uri: str = "http://localhost:8501") -> str:
    """Build the Google OAuth 2.0 consent screen URL."""
    client_id = os.getenv("GOOGLE_CLIENT_ID", "").strip()
    params = {
        "client_id": client_id,
        "redirect_uri": redirect_uri,
        "response_type": "code",
        "scope": "openid email profile",
        "access_type": "offline",
        "prompt": "select_account",
    }
    return f"{GOOGLE_AUTH_URL}?{urllib.parse.urlencode(params)}"


def exchange_google_code(
    code: str,
    redirect_uri: str = "http://localhost:8501",
) -> UserProfile:
    """Exchange Google OAuth authorization code for a UserProfile."""
    client_id = os.getenv("GOOGLE_CLIENT_ID", "").strip()
    client_secret = os.getenv("GOOGLE_CLIENT_SECRET", "").strip()
    if not client_id or not client_secret:
        raise ValueError("Google OAuth credentials are not configured.")

    payload = urllib.parse.urlencode(
        {
            "code": code,
            "client_id": client_id,
            "client_secret": client_secret,
            "redirect_uri": redirect_uri,
            "grant_type": "authorization_code",
        }
    ).encode("utf-8")

    req = urllib.request.Request(
        GOOGLE_TOKEN_URL,
        data=payload,
        headers={"Content-Type": "application/x-www-form-urlencoded"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=15) as resp:
        token_data = json.loads(resp.read().decode("utf-8"))

    access_token = token_data.get("access_token")
    if not access_token:
        raise ValueError("Failed to obtain access token from Google.")

    user_req = urllib.request.Request(
        GOOGLE_USERINFO_URL,
        headers={"Authorization": f"Bearer {access_token}"},
    )
    with urllib.request.urlopen(user_req, timeout=15) as resp:
        info = json.loads(resp.read().decode("utf-8"))

    email = str(info.get("email", "user@google.com"))
    return UserProfile(
        user_id=email.replace("@", "_at_").replace(".", "_"),
        name=str(info.get("name", email.split("@")[0])),
        email=email,
        avatar_url=str(info.get("picture", "")),
        provider="google",
    )


def create_local_user(name: str, email: str) -> UserProfile:
    """Create a local user profile for instant sign-in without OAuth setup."""
    clean_email = email.strip().lower() or "student@studylens.local"
    clean_name = name.strip() or clean_email.split("@")[0].title()
    safe_id = "".join(c if c.isalnum() else "_" for c in clean_email)
    return UserProfile(
        user_id=safe_id,
        name=clean_name,
        email=clean_email,
        avatar_url="",
        provider="local",
    )
