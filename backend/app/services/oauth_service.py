"""OAuth service — Google and GitHub Authorization Code Flow with account linking."""

import logging
import secrets
import time
from typing import Optional
from urllib.parse import urlencode

import httpx
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.core.exceptions import OAuthError
from app.models.user import User
from app.services.auth_service import AuthService

logger = logging.getLogger("codeintelis")

_oauth_states: dict[str, float] = {}
_STATE_TTL_SECONDS = 300


def _cleanup_expired_states() -> None:
    """Remove expired OAuth state entries."""
    now = time.time()
    expired = [k for k, v in _oauth_states.items() if v < now]
    for k in expired:
        del _oauth_states[k]


def generate_oauth_state() -> str:
    """Generate and store a CSRF state parameter."""
    _cleanup_expired_states()
    state = secrets.token_urlsafe(32)
    _oauth_states[state] = time.time() + _STATE_TTL_SECONDS
    return state


def validate_oauth_state(state: str) -> bool:
    """Validate and consume an OAuth state parameter. Returns True if valid."""
    _cleanup_expired_states()
    expiry = _oauth_states.pop(state, None)
    if expiry is None:
        return False
    return expiry > time.time()


class OAuthService:
    """Google and GitHub OAuth flows with account linking."""

    @staticmethod
    def get_google_auth_url() -> str:
        """Build Google OAuth authorization URL."""
        if not settings.GOOGLE_CLIENT_ID:
            raise OAuthError("Google OAuth is not configured")

        state = generate_oauth_state()
        params = {
            "client_id": settings.GOOGLE_CLIENT_ID,
            "redirect_uri": settings.GOOGLE_REDIRECT_URI,
            "response_type": "code",
            "scope": "openid email profile",
            "state": state,
            "access_type": "offline",
            "prompt": "consent",
        }
        return f"https://accounts.google.com/o/oauth2/v2/auth?{urlencode(params)}", state

    @staticmethod
    async def handle_google_callback(
        db: AsyncSession, code: str, state: str
    ) -> tuple[User, str, str]:
        """Exchange Google auth code for tokens and find/create user.

        Returns (user, access_token, refresh_token).
        """
        if not validate_oauth_state(state):
            raise OAuthError("Invalid or expired OAuth state", detail={"reason": "invalid_state"})

        async with httpx.AsyncClient(timeout=15) as client:
            token_resp = await client.post(
                "https://oauth2.googleapis.com/token",
                data={
                    "code": code,
                    "client_id": settings.GOOGLE_CLIENT_ID,
                    "client_secret": settings.GOOGLE_CLIENT_SECRET,
                    "redirect_uri": settings.GOOGLE_REDIRECT_URI,
                    "grant_type": "authorization_code",
                },
            )
            if token_resp.status_code != 200:
                logger.error(f"Google token exchange failed: {token_resp.text}")
                raise OAuthError(
                    "Failed to authenticate with Google",
                    detail={"reason": "token_exchange_failed"},
                )
            tokens = token_resp.json()

            userinfo_resp = await client.get(
                "https://www.googleapis.com/oauth2/v2/userinfo",
                headers={"Authorization": f"Bearer {tokens['access_token']}"},
            )
            if userinfo_resp.status_code != 200:
                raise OAuthError(
                    "Failed to fetch Google user info",
                    detail={"reason": "userinfo_failed"},
                )
            userinfo = userinfo_resp.json()

        email = userinfo.get("email")
        if not email:
            raise OAuthError("Google account has no email", detail={"reason": "no_email"})

        email_verified = userinfo.get("verified_email", False)

        user = await OAuthService._find_or_create_user(
            db,
            provider="google",
            oauth_id=str(userinfo["id"]),
            email=email,
            email_verified=email_verified,
            full_name=userinfo.get("name", email.split("@")[0]),
            avatar_url=userinfo.get("picture"),
        )

        access_token, refresh_token = await AuthService.create_tokens_for_user(db, user)
        return user, access_token, refresh_token

    @staticmethod
    def get_github_auth_url() -> str:
        """Build GitHub OAuth authorization URL."""
        if not settings.GITHUB_CLIENT_ID:
            raise OAuthError("GitHub OAuth is not configured")

        state = generate_oauth_state()
        params = {
            "client_id": settings.GITHUB_CLIENT_ID,
            "redirect_uri": settings.GITHUB_REDIRECT_URI,
            "scope": "read:user user:email",
            "state": state,
        }
        return f"https://github.com/login/oauth/authorize?{urlencode(params)}", state

    @staticmethod
    async def handle_github_callback(
        db: AsyncSession, code: str, state: str
    ) -> tuple[User, str, str]:
        """Exchange GitHub auth code for tokens and find/create user.

        Returns (user, access_token, refresh_token).
        """
        if not validate_oauth_state(state):
            raise OAuthError("Invalid or expired OAuth state", detail={"reason": "invalid_state"})

        async with httpx.AsyncClient(timeout=15) as client:
            token_resp = await client.post(
                "https://github.com/login/oauth/access_token",
                json={
                    "client_id": settings.GITHUB_CLIENT_ID,
                    "client_secret": settings.GITHUB_CLIENT_SECRET,
                    "code": code,
                    "redirect_uri": settings.GITHUB_REDIRECT_URI,
                },
                headers={"Accept": "application/json"},
            )
            if token_resp.status_code != 200:
                logger.error(f"GitHub token exchange failed: {token_resp.text}")
                raise OAuthError(
                    "Failed to authenticate with GitHub",
                    detail={"reason": "token_exchange_failed"},
                )
            token_data = token_resp.json()
            gh_access_token = token_data.get("access_token")
            if not gh_access_token:
                raise OAuthError(
                    "Failed to authenticate with GitHub",
                    detail={"reason": "no_access_token"},
                )

            user_resp = await client.get(
                "https://api.github.com/user",
                headers={
                    "Authorization": f"Bearer {gh_access_token}",
                    "Accept": "application/vnd.github+json",
                },
            )
            if user_resp.status_code != 200:
                raise OAuthError(
                    "Failed to fetch GitHub user info",
                    detail={"reason": "userinfo_failed"},
                )
            gh_user = user_resp.json()

            email = gh_user.get("email")
            email_verified = False
            if not email:
                emails_resp = await client.get(
                    "https://api.github.com/user/emails",
                    headers={
                        "Authorization": f"Bearer {gh_access_token}",
                        "Accept": "application/vnd.github+json",
                    },
                )
                if emails_resp.status_code == 200:
                    for em in emails_resp.json():
                        if em.get("primary") and em.get("verified"):
                            email = em["email"]
                            email_verified = True
                            break
                    if not email:
                        for em in emails_resp.json():
                            if em.get("verified"):
                                email = em["email"]
                                email_verified = True
                                break
            else:
                email_verified = True

            if not email:
                raise OAuthError("GitHub account has no verified email", detail={"reason": "no_email"})

        user = await OAuthService._find_or_create_user(
            db,
            provider="github",
            oauth_id=str(gh_user["id"]),
            email=email,
            email_verified=email_verified,
            full_name=gh_user.get("name") or gh_user.get("login", email.split("@")[0]),
            avatar_url=gh_user.get("avatar_url"),
        )

        access_token, refresh_token = await AuthService.create_tokens_for_user(db, user)
        return user, access_token, refresh_token

    @staticmethod
    async def _find_or_create_user(
        db: AsyncSession,
        provider: str,
        oauth_id: str,
        email: str,
        email_verified: bool,
        full_name: str,
        avatar_url: Optional[str],
    ) -> User:
        """Find existing user or create new one, with account linking.

        Linking rules:
        1. Match by (oauth_provider, oauth_id) → returning OAuth user
        2. Match by email (verified only) → link accounts
        3. No match → create new user
        """
        result = await db.execute(
            select(User).where(
                User.oauth_provider == provider,
                User.oauth_id == oauth_id,
            )
        )
        user = result.scalar_one_or_none()
        if user:
            if avatar_url and user.avatar_url != avatar_url:
                user.avatar_url = avatar_url
                await db.flush()
            return user

        if email_verified:
            result = await db.execute(
                select(User).where(User.email == email)
            )
            user = result.scalar_one_or_none()
            if user:
                user.oauth_provider = provider
                user.oauth_id = oauth_id
                user.is_verified = True
                if avatar_url:
                    user.avatar_url = avatar_url
                if not user.full_name or user.full_name == email.split("@")[0]:
                    user.full_name = full_name
                await db.flush()
                logger.info(
                    f"Linked {provider} account to existing user",
                    extra={"email": email, "provider": provider},
                )
                return user

        if not email_verified:
            existing = await db.execute(
                select(User).where(User.email == email)
            )
            if existing.scalar_one_or_none():
                raise OAuthError(
                    f"An account with this email already exists. "
                    f"Please log in with your password or use a verified {provider} email.",
                    detail={"reason": "email_conflict_unverified"},
                )

        user = User(
            email=email,
            hashed_password=None,
            full_name=full_name,
            oauth_provider=provider,
            oauth_id=oauth_id,
            is_verified=email_verified,
            avatar_url=avatar_url,
            role="user",
        )
        db.add(user)
        await db.flush()
        await db.refresh(user)
        logger.info(
            f"Created new user via {provider} OAuth",
            extra={"email": email, "provider": provider},
        )
        return user
