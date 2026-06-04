"""Application configuration loaded from environment variables."""

from pydantic_settings import BaseSettings
from pydantic import Field, computed_field
from typing import Optional


class Settings(BaseSettings):
    """Central configuration for the CodeIntelis platform."""

    APP_NAME: str = "CodeIntelis"
    APP_VERSION: str = "2.0.0"
    DEBUG: bool = False
    ENVIRONMENT: str = "development"

    DB_DRIVER: str = "postgresql+asyncpg"
    DB_HOST: str = "localhost"
    DB_PORT: int = 5432
    DB_NAME: str = "codeintelis"
    DB_USER: str = "postgres"
    DB_PASSWORD: str = ""

    DATABASE_URL: Optional[str] = None

    DATABASE_POOL_SIZE: int = 20
    DATABASE_MAX_OVERFLOW: int = 10
    DATABASE_POOL_RECYCLE: int = 1800

    @computed_field  # type: ignore[prop-decorator]
    @property
    def EFFECTIVE_DATABASE_URL(self) -> str:
        """Build connection string from parts, or use explicit override."""
        if self.DATABASE_URL:
            return self.DATABASE_URL
        if self.DB_DRIVER.startswith("sqlite"):
            return f"{self.DB_DRIVER}:///./{self.DB_NAME}.db"
        return f"{self.DB_DRIVER}://{self.DB_USER}:{self.DB_PASSWORD}@{self.DB_HOST}:{self.DB_PORT}/{self.DB_NAME}"

    JWT_SECRET: str = ""
    JWT_ALGORITHM: str = "HS256"
    JWT_EXPIRY_MINUTES: int = 60 * 24
    ACCESS_TOKEN_EXPIRY_MINUTES: int = 15
    REFRESH_TOKEN_EXPIRY_DAYS: int = 7

    GOOGLE_CLIENT_ID: Optional[str] = None
    GOOGLE_CLIENT_SECRET: Optional[str] = None
    GOOGLE_REDIRECT_URI: str = "http://localhost:5173/auth/google/callback"
    GITHUB_CLIENT_ID: Optional[str] = None
    GITHUB_CLIENT_SECRET: Optional[str] = None
    GITHUB_REDIRECT_URI: str = "http://localhost:5173/auth/github/callback"
    FRONTEND_URL: str = "http://localhost:5173"

    MAX_LOGIN_ATTEMPTS: int = 5
    LOCKOUT_DURATION_MINUTES: int = 15

    AZURE_STORAGE_CONNECTION_STRING: Optional[str] = None
    AZURE_STORAGE_CONTAINER: str = "uploads"

    AI_PROVIDER: str = ""
    AI_API_KEY: Optional[str] = None
    AI_MODEL: str = ""
    AI_TEMPERATURE: float = 0.0
    AI_MAX_TOKENS: int = 8192
    AI_REQUEST_TIMEOUT: int = 120

    ANTHROPIC_API_KEY: Optional[str] = None
    ANTHROPIC_MODEL: str = ""

    CLAUDE_INPUT_COST_PER_MTK: float = 3.0
    CLAUDE_OUTPUT_COST_PER_MTK: float = 15.0
    AI_BUDGET_LIMIT_USD: float = 0.0

    ENABLE_PROMPT_CACHING: bool = True
    ENABLE_RESULT_CACHE: bool = True
    RESULT_CACHE_TTL_SECONDS: int = 3600
    RESULT_CACHE_MAX_SIZE: int = 256

    SERVICE_BUS_CONNECTION_STRING: Optional[str] = None
    SERVICE_BUS_QUEUE_NAME: str = "analysis-jobs"

    MAX_UPLOAD_SIZE_MB: int = 500
    ALLOWED_EXTENSIONS: list[str] = [".zip"]

    MAX_CONCURRENT_AGENTS: int = 10
    AGENT_MAX_RETRIES: int = 3

    STRUCTURED_LOGGING: bool = False
    INJECTION_SCORE_THRESHOLD: int = 3
    OUTPUT_SAFETY_CHECK_ENABLED: bool = True
    AGENT_RATE_LIMIT_PER_USER: int = 50
    AGENT_RATE_LIMIT_WINDOW_SECONDS: int = 3600

    SANDBOX_MODE: str = "subprocess"
    SANDBOX_TIMEOUT_SECONDS: int = 30
    SANDBOX_MAX_MEMORY_MB: int = 256
    CODE_MIGRATION_MAX_FILES: int = 50
    CODE_MIGRATION_MAX_FILE_SIZE: int = 100_000
    SUPPORTED_MIGRATION_TARGETS: list[str] = [
        "Python", "JavaScript", "TypeScript", "Go", "Java", "Rust", "C#",
    ]

    RATE_LIMIT_REQUESTS: int = 100
    RATE_LIMIT_WINDOW_SECONDS: int = 60

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        case_sensitive = True


settings = Settings()
