"""Dependency injection helpers."""

from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials

from app.db.session import get_db
from app.core.security import (
    get_current_user_id,
    _resolve_user,
    require_role,
    security_scheme,
    decode_access_token,
)
from sqlalchemy.ext.asyncio import AsyncSession


async def get_current_user(
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
):
    """Load full User object with proper DB session injection."""
    return await _resolve_user(db, user_id)


__all__ = ["get_db", "get_current_user_id", "get_current_user", "require_role"]
