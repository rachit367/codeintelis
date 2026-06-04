"""Project ORM model — PostgreSQL production version."""

from __future__ import annotations

import enum
import uuid
from datetime import datetime, timezone

from sqlalchemy import BigInteger, Enum as SAEnum, ForeignKey, Integer, String, Text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import AuditMixin, Base


class ProjectStatus(str, enum.Enum):
    UPLOADED = "uploaded"
    ANALYZING = "analyzing"
    ANALYZED = "analyzed"
    MIGRATING = "migrating"
    COMPLETED = "completed"
    FAILED = "failed"


class Project(AuditMixin, Base):
    __tablename__ = "projects"

    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid.uuid4()),
    )
    user_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("users.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    status: Mapped[ProjectStatus] = mapped_column(
        SAEnum(
            ProjectStatus,
            name="project_status",
            create_type=False,
            values_callable=lambda enum_cls: [e.value for e in enum_cls],
        ),
        default=ProjectStatus.UPLOADED,
        nullable=False,
    )
    blob_url: Mapped[str | None] = mapped_column(Text, nullable=True)
    file_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    total_size_bytes: Mapped[int] = mapped_column(BigInteger, default=0, nullable=False)

    languages: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    frameworks: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    entry_points: Mapped[list | None] = mapped_column(JSONB, nullable=True)
    dependency_summary: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    file_tree: Mapped[dict | None] = mapped_column(JSONB, nullable=True)

    architecture_summary: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    dependency_graph: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    risk_assessment: Mapped[list | None] = mapped_column(JSONB, nullable=True)
    pdf_report_markdown: Mapped[str | None] = mapped_column(Text, nullable=True)

    created_by: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("users.id"), nullable=True,
    )

    owner = relationship("User", back_populates="projects", foreign_keys=[user_id])
    project_languages: Mapped[list] = relationship(
        "ProjectLanguage", back_populates="project",
        cascade="all, delete-orphan", lazy="selectin",
    )
    file_analyses: Mapped[list] = relationship(
        "FileAnalysis", back_populates="project",
        cascade="all, delete-orphan", lazy="noload",
    )
    migration_reports: Mapped[list] = relationship(
        "MigrationReport", back_populates="project",
        cascade="all, delete-orphan", lazy="noload",
    )
    code_migration_reports: Mapped[list] = relationship(
        "CodeMigrationReport", back_populates="project",
        cascade="all, delete-orphan", lazy="noload",
    )
