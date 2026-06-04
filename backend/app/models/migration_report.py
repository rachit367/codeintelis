"""MigrationReport ORM model — PostgreSQL production version."""

from __future__ import annotations

import enum
import uuid
from datetime import datetime, timezone

from sqlalchemy import Enum as SAEnum, ForeignKey, Index, String, Text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import AuditMixin, Base


class StrategyType(str, enum.Enum):
    LIFT_SHIFT = "lift_shift"
    MICROSERVICES = "microservices"


class MigrationStatus(str, enum.Enum):
    PENDING = "pending"
    GENERATING = "generating"
    COMPLETED = "completed"
    FAILED = "failed"


class MigrationReport(AuditMixin, Base):
    __tablename__ = "migration_reports"

    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid.uuid4()),
    )
    project_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("projects.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    strategy_type: Mapped[StrategyType] = mapped_column(
        SAEnum(
            StrategyType,
            name="migration_strategy_type",
            create_type=False,
            values_callable=lambda enum_cls: [e.value for e in enum_cls],
        ),
        nullable=False,
    )
    status: Mapped[MigrationStatus] = mapped_column(
        SAEnum(
            MigrationStatus,
            name="migration_status",
            create_type=False,
            values_callable=lambda enum_cls: [e.value for e in enum_cls],
        ),
        default=MigrationStatus.PENDING,
        nullable=False,
    )

    report_data: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    architecture_diagram: Mapped[str | None] = mapped_column(Text, nullable=True)
    deployment_plan: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    cost_estimate: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    service_decomposition: Mapped[list | None] = mapped_column(JSONB, nullable=True)
    migration_phases: Mapped[list | None] = mapped_column(JSONB, nullable=True)
    risks: Mapped[list | None] = mapped_column(JSONB, nullable=True)
    timeline: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    ci_cd_plan: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    monitoring_plan: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    security_plan: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    pdf_report_markdown: Mapped[str | None] = mapped_column(Text, nullable=True)

    project = relationship("Project", back_populates="migration_reports")

    __table_args__ = (
        Index("ix_migration_reports_project_created", "project_id", "created_at"),
    )
