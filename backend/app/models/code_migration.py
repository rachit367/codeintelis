"""Code migration report model for language-to-language code conversion.

Tracks the 5-step pipeline: Understanding -> Migration -> Validation -> Testing -> Packaging.
Each step's output is stored as JSONB, enabling per-step progress tracking.
"""

from __future__ import annotations

import enum
import uuid
from datetime import datetime, timezone

from sqlalchemy import (
    DateTime,
    Enum as SAEnum,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import AuditMixin, Base

try:
    from sqlalchemy.dialects.postgresql import JSONB
except ImportError:
    from sqlalchemy import JSON as JSONB  # type: ignore[assignment]


class CodeMigrationStatus(str, enum.Enum):
    PENDING = "pending"
    UNDERSTANDING = "understanding"
    MIGRATING = "migrating"
    VALIDATING = "validating"
    TESTING = "testing"
    PACKAGING = "packaging"
    COMPLETED = "completed"
    FAILED = "failed"


class CodeMigrationReport(AuditMixin, Base):
    __tablename__ = "code_migration_reports"

    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid.uuid4())
    )
    project_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("projects.id", ondelete="CASCADE"), nullable=False,
    )

    source_language: Mapped[str] = mapped_column(String(50), nullable=False)
    target_language: Mapped[str] = mapped_column(String(50), nullable=False)

    status: Mapped[str] = mapped_column(
        SAEnum(CodeMigrationStatus, name="code_migration_status", create_constraint=False),
        nullable=False,
        default=CodeMigrationStatus.PENDING,
    )
    current_step: Mapped[int] = mapped_column(Integer, nullable=False, default=0)

    source_analysis: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    migrated_files: Mapped[list | None] = mapped_column(JSONB, nullable=True)
    validation_report: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    test_report: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    package_manifest: Mapped[dict | None] = mapped_column(JSONB, nullable=True)

    final_output_url: Mapped[str | None] = mapped_column(Text, nullable=True)
    error_details: Mapped[str | None] = mapped_column(Text, nullable=True)
    step_timings: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    pdf_report_markdown: Mapped[str | None] = mapped_column(Text, nullable=True)

    project = relationship("Project", back_populates="code_migration_reports")

    __table_args__ = (
        Index("ix_code_migration_project_created", "project_id", "created_at"),
    )
