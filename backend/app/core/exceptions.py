"""Custom exception hierarchy and global FastAPI exception handlers."""

from fastapi import FastAPI, Request, status
from fastapi.responses import JSONResponse
import logging

logger = logging.getLogger("codeintelis")


class CodeMigrateError(Exception):
    """Base exception for all application errors."""

    def __init__(self, message: str, status_code: int = 500, detail: dict | None = None):
        self.message = message
        self.status_code = status_code
        self.detail = detail or {}
        super().__init__(self.message)


class AuthError(CodeMigrateError):
    def __init__(self, message: str = "Authentication failed"):
        super().__init__(message, status_code=status.HTTP_401_UNAUTHORIZED)


class ForbiddenError(CodeMigrateError):
    def __init__(self, message: str = "Action not permitted"):
        super().__init__(message, status_code=status.HTTP_403_FORBIDDEN)


class NotFoundError(CodeMigrateError):
    def __init__(self, resource: str = "Resource"):
        super().__init__(f"{resource} not found", status_code=status.HTTP_404_NOT_FOUND)


class IngestionError(CodeMigrateError):
    def __init__(self, message: str = "File ingestion failed"):
        super().__init__(message, status_code=status.HTTP_422_UNPROCESSABLE_ENTITY)


class AnalysisError(CodeMigrateError):
    def __init__(self, message: str = "Code analysis failed"):
        super().__init__(message, status_code=status.HTTP_500_INTERNAL_SERVER_ERROR)


class MigrationError(CodeMigrateError):
    def __init__(self, message: str = "Migration planning failed"):
        super().__init__(message, status_code=status.HTTP_500_INTERNAL_SERVER_ERROR)


class RateLimitError(CodeMigrateError):
    def __init__(self):
        super().__init__(
            "Rate limit exceeded", status_code=status.HTTP_429_TOO_MANY_REQUESTS
        )


class AccountLockedError(AuthError):
    def __init__(self, locked_until: str = ""):
        detail = {"locked_until": locked_until} if locked_until else {}
        super().__init__(message="Account temporarily locked due to too many failed attempts")
        self.detail = detail


class OAuthError(CodeMigrateError):
    def __init__(self, message: str = "OAuth authentication failed", detail: dict | None = None):
        super().__init__(message, status_code=status.HTTP_400_BAD_REQUEST, detail=detail)


class TokenExpiredError(AuthError):
    def __init__(self):
        super().__init__(message="Refresh token has expired")


class TokenRevokedError(AuthError):
    def __init__(self):
        super().__init__(message="Token has been revoked")


def register_exception_handlers(app: FastAPI) -> None:
    """Attach global exception handlers to the FastAPI app."""

    @app.exception_handler(CodeMigrateError)
    async def codemigrate_error_handler(
        request: Request, exc: CodeMigrateError
    ) -> JSONResponse:
        logger.error(
            "app_error",
            extra={
                "error_type": type(exc).__name__,
                "message": exc.message,
                "path": request.url.path,
            },
        )
        return JSONResponse(
            status_code=exc.status_code,
            content={
                "error": type(exc).__name__,
                "message": exc.message,
                "detail": exc.detail,
            },
        )

    @app.exception_handler(Exception)
    async def unhandled_error_handler(
        request: Request, exc: Exception
    ) -> JSONResponse:
        logger.exception(
            "unhandled_error",
            extra={"path": request.url.path, "error": str(exc)},
        )
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content={
                "error": "InternalServerError",
                "message": "An unexpected error occurred. Please try again.",
            },
        )
