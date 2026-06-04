"""ORM model registry — import all models so SQLAlchemy registers them."""

from app.models.base import Base, AuditMixin
from app.models.user import User
from app.models.project import Project, ProjectStatus
from app.models.project_language import ProjectLanguage
from app.models.file_analysis import FileAnalysis
from app.models.migration_report import MigrationReport, StrategyType, MigrationStatus
from app.models.audit_log import AuditLog
from app.models.refresh_token import RefreshToken
from app.models.dead_letter import DeadLetter
from app.models.code_migration import CodeMigrationReport, CodeMigrationStatus

__all__ = [
    "Base",
    "AuditMixin",
    "User",
    "Project",
    "ProjectStatus",
    "ProjectLanguage",
    "FileAnalysis",
    "MigrationReport",
    "StrategyType",
    "MigrationStatus",
    "AuditLog",
    "RefreshToken",
    "DeadLetter",
    "CodeMigrationReport",
    "CodeMigrationStatus",
]
