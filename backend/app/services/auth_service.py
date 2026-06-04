"""Auth service — user management, token lifecycle, brute-force protection."""

import logging
from datetime import datetime, timedelta, timezone
from typing import Optional

from sqlalchemy import delete, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.core.exceptions import (
    AccountLockedError,
    AuthError,
    TokenExpiredError,
    TokenRevokedError,
)
from app.core.security import (
    create_access_token,
    create_refresh_token,
    hash_password,
    hash_token,
    verify_password,
)
from app.models.refresh_token import RefreshToken
from app.models.user import User

logger = logging.getLogger("codeintelis")


class AuthService:
    """User authentication, token management, and brute-force protection."""

    @staticmethod
    async def register_user(
        db: AsyncSession, email: str, password: str, full_name: str
    ) -> User:
        """Register a new user with email+password. Raises ValueError if email exists."""
        result = await db.execute(select(User).where(User.email == email))
        if result.scalar_one_or_none():
            raise ValueError("Email already registered")

        user = User(
            email=email,
            hashed_password=hash_password(password),
            full_name=full_name,
            is_verified=False,
            role="user",
        )
        db.add(user)
        await db.flush()
        await db.refresh(user)
        return user

    @staticmethod
    async def authenticate(
        db: AsyncSession, email: str, password: str
    ) -> tuple[User, str, str]:
        """Authenticate with email+password. Returns (user, access_token, refresh_token).

        Raises AuthError on bad credentials, AccountLockedError if locked.
        """
        result = await db.execute(select(User).where(User.email == email))
        user = result.scalar_one_or_none()

        if user and user.locked_until and user.locked_until > datetime.now(timezone.utc):
            raise AccountLockedError(
                locked_until=user.locked_until.isoformat()
            )

        if not user or not user.hashed_password or not verify_password(password, user.hashed_password):
            if user:
                user.failed_login_attempts += 1
                if user.failed_login_attempts >= settings.MAX_LOGIN_ATTEMPTS:
                    user.locked_until = datetime.now(timezone.utc) + timedelta(
                        minutes=settings.LOCKOUT_DURATION_MINUTES
                    )
                    logger.warning(
                        f"Account locked due to {user.failed_login_attempts} failed attempts",
                        extra={"email": email},
                    )
                await db.flush()
            raise AuthError("Invalid email or password")

        user.failed_login_attempts = 0
        user.locked_until = None

        access_token = create_access_token(
            data={"sub": user.id, "email": user.email, "role": user.role}
        )
        raw_refresh = create_refresh_token()
        await AuthService._store_refresh_token(db, user.id, raw_refresh)

        await db.flush()
        return user, access_token, raw_refresh

    @staticmethod
    async def refresh_tokens(
        db: AsyncSession, raw_token: str
    ) -> tuple[str, str]:
        """Rotate refresh token. Returns (new_access_token, new_refresh_token).

        Implements stolen-token detection: if a revoked token is reused,
        all tokens for that user are revoked.
        """
        token_hash_value = hash_token(raw_token)

        result = await db.execute(
            select(RefreshToken).where(RefreshToken.token_hash == token_hash_value)
        )
        token_record = result.scalar_one_or_none()

        if not token_record:
            raise AuthError("Invalid refresh token")

        if token_record.revoked:
            logger.warning(
                "Refresh token reuse detected — revoking all user tokens",
                extra={"user_id": token_record.user_id},
            )
            await AuthService.revoke_all_user_tokens(db, token_record.user_id)
            await db.flush()
            raise TokenRevokedError()

        if token_record.expires_at < datetime.now(timezone.utc):
            token_record.revoked = True
            await db.flush()
            raise TokenExpiredError()

        user_result = await db.execute(
            select(User).where(User.id == token_record.user_id)
        )
        user = user_result.scalar_one_or_none()
        if not user or not user.is_active:
            raise AuthError("User account is inactive")

        token_record.revoked = True

        new_raw_refresh = create_refresh_token()
        new_record = await AuthService._store_refresh_token(
            db, user.id, new_raw_refresh
        )
        token_record.replaced_by = new_record.id

        access_token = create_access_token(
            data={"sub": user.id, "email": user.email, "role": user.role}
        )

        await db.flush()
        return access_token, new_raw_refresh

    @staticmethod
    async def logout(db: AsyncSession, raw_token: str) -> None:
        """Revoke a refresh token (logout)."""
        token_hash_value = hash_token(raw_token)
        result = await db.execute(
            select(RefreshToken).where(RefreshToken.token_hash == token_hash_value)
        )
        token_record = result.scalar_one_or_none()
        if token_record:
            token_record.revoked = True
            await db.flush()

    @staticmethod
    async def revoke_all_user_tokens(db: AsyncSession, user_id: str) -> None:
        """Revoke all refresh tokens for a user (e.g., after stolen token detection)."""
        await db.execute(
            update(RefreshToken)
            .where(RefreshToken.user_id == user_id, RefreshToken.revoked == False)
            .values(revoked=True)
        )

    @staticmethod
    async def get_user_by_id(db: AsyncSession, user_id: str) -> Optional[User]:
        """Fetch a user by ID."""
        result = await db.execute(select(User).where(User.id == user_id))
        return result.scalar_one_or_none()

    @staticmethod
    async def get_user_by_email(db: AsyncSession, email: str) -> Optional[User]:
        """Fetch a user by email."""
        result = await db.execute(select(User).where(User.email == email))
        return result.scalar_one_or_none()

    @staticmethod
    async def create_tokens_for_user(
        db: AsyncSession, user: User
    ) -> tuple[str, str]:
        """Create access + refresh token pair for a user (used by OAuth flow)."""
        access_token = create_access_token(
            data={"sub": user.id, "email": user.email, "role": user.role}
        )
        raw_refresh = create_refresh_token()
        await AuthService._store_refresh_token(db, user.id, raw_refresh)
        await db.flush()
        return access_token, raw_refresh

    @staticmethod
    async def _store_refresh_token(
        db: AsyncSession, user_id: str, raw_token: str
    ) -> RefreshToken:
        """Hash and store a refresh token in the database."""
        record = RefreshToken(
            user_id=user_id,
            token_hash=hash_token(raw_token),
            expires_at=datetime.now(timezone.utc)
            + timedelta(days=settings.REFRESH_TOKEN_EXPIRY_DAYS),
        )
        db.add(record)
        await db.flush()
        await db.refresh(record)
        return record

    @staticmethod
    async def cleanup_expired_tokens(db: AsyncSession) -> int:
        """Delete expired refresh tokens. Returns count deleted."""
        result = await db.execute(
            delete(RefreshToken).where(
                RefreshToken.expires_at < datetime.now(timezone.utc)
            )
        )
        await db.flush()
        return result.rowcount
