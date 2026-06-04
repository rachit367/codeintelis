"""Async SQLAlchemy engine and session factory — PostgreSQL production configuration.

Dual connection pools:
- Web pool (QueuePool): bounded for API request handlers
- Background pool (NullPool): one-off connections for long-running analysis/migration tasks

Falls back to SQLite for local development if DATABASE_URL starts with 'sqlite'.
"""

from __future__ import annotations

from sqlalchemy.ext.asyncio import (
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from sqlalchemy.pool import NullPool

from app.config import settings

_is_sqlite = settings.DB_DRIVER.startswith("sqlite")

_web_engine_kwargs: dict = {
    "echo": settings.DEBUG,
}

if _is_sqlite:
    pass
else:
    _web_engine_kwargs.update({
        "pool_size": settings.DATABASE_POOL_SIZE,
        "max_overflow": settings.DATABASE_MAX_OVERFLOW,
        "pool_pre_ping": True,
        "pool_recycle": settings.DATABASE_POOL_RECYCLE,
        "connect_args": {
            "server_settings": {
                "jit": "off",
                "statement_timeout": "30000",
            },
            "command_timeout": 60,
        },
    })

engine = create_async_engine(settings.EFFECTIVE_DATABASE_URL, **_web_engine_kwargs)

if _is_sqlite:
    background_engine = engine
else:
    background_engine = create_async_engine(
        settings.EFFECTIVE_DATABASE_URL,
        echo=settings.DEBUG,
        poolclass=NullPool,
        pool_pre_ping=True,
        connect_args={
            "server_settings": {
                "jit": "off",
                "statement_timeout": "300000",
            },
            "command_timeout": 360,
        },
    )

async_session_factory = async_sessionmaker(
    engine,
    class_=AsyncSession,
    expire_on_commit=False,
)

background_session_factory = async_sessionmaker(
    background_engine,
    class_=AsyncSession,
    expire_on_commit=False,
)

from app.models.base import Base  # noqa: E402


async def get_db() -> AsyncSession:
    """FastAPI dependency that yields an async DB session.

    IMPORTANT: Does NOT auto-commit. Write endpoints must call
    `await db.commit()` explicitly. Rolls back on exception.
    """
    async with async_session_factory() as session:
        try:
            yield session
        except Exception:
            await session.rollback()
            raise
