"""Authentication endpoints: register, login, OAuth, token management."""

import logging

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import JSONResponse
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.core.exceptions import AccountLockedError, AuthError, OAuthError
from app.db.session import get_db
from app.dependencies import get_current_user
from app.models.user import User
from app.schemas.auth import (
    LoginRequest,
    LogoutRequest,
    OAuthCallbackRequest,
    RefreshRequest,
    RegisterRequest,
    TokenResponse,
    UserResponse,
)
from app.services.auth_service import AuthService
from app.services.oauth_service import OAuthService

logger = logging.getLogger("codeintelis")

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post("/register", response_model=UserResponse, status_code=201)
async def register(body: RegisterRequest, db: AsyncSession = Depends(get_db)):
    """Register a new user account."""
    try:
        user = await AuthService.register_user(
            db, email=body.email, password=body.password, full_name=body.full_name
        )
        await db.commit()
        return user
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(e))


@router.post("/login", response_model=TokenResponse)
async def login(body: LoginRequest, db: AsyncSession = Depends(get_db)):
    """Authenticate with email+password and receive JWT + refresh token."""
    user, access_token, refresh_token = await AuthService.authenticate(
        db, email=body.email, password=body.password
    )
    await db.commit()
    return TokenResponse(
        access_token=access_token,
        refresh_token=refresh_token,
    )


@router.get("/me", response_model=UserResponse)
async def get_profile(user: User = Depends(get_current_user)):
    """Get the current user's profile."""
    return user


@router.post("/refresh", response_model=TokenResponse)
async def refresh(body: RefreshRequest, db: AsyncSession = Depends(get_db)):
    """Rotate refresh token and get new access + refresh token pair."""
    access_token, refresh_token = await AuthService.refresh_tokens(
        db, raw_token=body.refresh_token
    )
    await db.commit()
    return TokenResponse(
        access_token=access_token,
        refresh_token=refresh_token,
    )


@router.post("/logout", status_code=204)
async def logout(body: LogoutRequest, db: AsyncSession = Depends(get_db)):
    """Revoke refresh token (logout)."""
    await AuthService.logout(db, raw_token=body.refresh_token)
    await db.commit()
    return None


@router.get("/google")
async def google_auth():
    """Get Google OAuth authorization URL. Frontend should redirect user to this URL."""
    try:
        auth_url, state = OAuthService.get_google_auth_url()
        return {"auth_url": auth_url, "state": state}
    except OAuthError:
        raise HTTPException(
            status_code=status.HTTP_501_NOT_IMPLEMENTED,
            detail="Google OAuth is not configured",
        )


@router.post("/google/callback", response_model=TokenResponse)
async def google_callback(
    body: OAuthCallbackRequest, db: AsyncSession = Depends(get_db)
):
    """Handle Google OAuth callback. Frontend sends the code + state after redirect."""
    user, access_token, refresh_token = await OAuthService.handle_google_callback(
        db, code=body.code, state=body.state
    )
    await db.commit()
    return TokenResponse(
        access_token=access_token,
        refresh_token=refresh_token,
    )


@router.get("/github")
async def github_auth():
    """Get GitHub OAuth authorization URL. Frontend should redirect user to this URL."""
    try:
        auth_url, state = OAuthService.get_github_auth_url()
        return {"auth_url": auth_url, "state": state}
    except OAuthError:
        raise HTTPException(
            status_code=status.HTTP_501_NOT_IMPLEMENTED,
            detail="GitHub OAuth is not configured",
        )


@router.post("/github/callback", response_model=TokenResponse)
async def github_callback(
    body: OAuthCallbackRequest, db: AsyncSession = Depends(get_db)
):
    """Handle GitHub OAuth callback. Frontend sends the code + state after redirect."""
    user, access_token, refresh_token = await OAuthService.handle_github_callback(
        db, code=body.code, state=body.state
    )
    await db.commit()
    return TokenResponse(
        access_token=access_token,
        refresh_token=refresh_token,
    )
