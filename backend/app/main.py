"""FastAPI application entry point."""

import asyncio
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.core.exceptions import register_exception_handlers
from app.core.logging import configure_logging
from app.core.middleware import RateLimitMiddleware, RequestLoggingMiddleware, SecurityHeadersMiddleware
from app.core.storage import blob_storage

configure_logging(debug=settings.DEBUG, structured_json=settings.STRUCTURED_LOGGING)
logger = logging.getLogger("codeintelis")


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Initialize and tear down application resources."""
    logger.info(f"Starting {settings.APP_NAME} v{settings.APP_VERSION}")

    from app.models import Base  # noqa: F401
    from app.db.session import engine

    if settings.DB_DRIVER.startswith("sqlite"):
        async with engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)
        logger.info("SQLite tables auto-created (dev mode)")
    else:
        logger.info("PostgreSQL: schema managed by Alembic migrations")

    await blob_storage.initialize()
    logger.info("Storage initialized")

    from app.providers.factory import initialize_provider
    initialize_provider()
    logger.info(f"AI provider initialized: {settings.AI_PROVIDER} ({settings.AI_MODEL})")

    cleanup_task = asyncio.create_task(_periodic_token_cleanup())

    yield

    cleanup_task.cancel()
    try:
        await cleanup_task
    except asyncio.CancelledError:
        pass

    from app.providers.factory import shutdown_provider
    await shutdown_provider()
    await blob_storage.close()
    logger.info("Application shutdown complete")


async def _periodic_token_cleanup():
    """Background task: clean up expired refresh tokens every hour."""
    from app.db.session import background_session_factory
    from app.services.auth_service import AuthService

    while True:
        try:
            await asyncio.sleep(3600)
            async with background_session_factory() as db:
                count = await AuthService.cleanup_expired_tokens(db)
                await db.commit()
                if count:
                    logger.info(f"Cleaned up {count} expired refresh tokens")
        except asyncio.CancelledError:
            break
        except Exception:
            logger.exception("Error during token cleanup")


app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description="Enterprise Codebase Analysis & Migration Platform",
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan,
)

_allowed_origins = [
    o.strip() for o in settings.FRONTEND_URL.split(",") if o.strip()
] or ["http://localhost:5173"]

app.add_middleware(
    CORSMiddleware,
    allow_origins=_allowed_origins,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
    allow_headers=["Content-Type", "Authorization"],
)

app.add_middleware(SecurityHeadersMiddleware)
app.add_middleware(RequestLoggingMiddleware)
app.add_middleware(RateLimitMiddleware)

register_exception_handlers(app)

from app.api.health import router as health_router
from app.api.auth import router as auth_router
from app.api.projects import router as projects_router
from app.api.analysis import router as analysis_router
from app.api.migration import router as migration_router
from app.api.reports import router as reports_router
from app.api.code_migration import router as code_migration_router

app.include_router(health_router, prefix="/api")
app.include_router(auth_router, prefix="/api")
app.include_router(projects_router, prefix="/api")
app.include_router(analysis_router, prefix="/api")
app.include_router(migration_router, prefix="/api")
app.include_router(reports_router, prefix="/api")
app.include_router(code_migration_router, prefix="/api")


@app.get("/")
async def root():
    return {
        "service": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "docs": "/docs",
    }
