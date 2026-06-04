"""User ORM model — PostgreSQL production version."""

from __future__ import annotations

import uuid
from datetime import datetime, timezone

from sqlalchemy import Boolean, DateTime, Integer, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import AuditMixin, Base


class User(AuditMixin, Base):
    __tablename__ = "users"
    __table_args__ = (
        UniqueConstraint("oauth_provider", "oauth_id", name="uq_user_oauth"),
    )

    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid.uuid4()),
    )
    email: Mapped[str] = mapped_column(
        String(255), unique=True, index=True, nullable=False,
    )
    hashed_password: Mapped[str | None] = mapped_column(
        String(255), nullable=True,
    )
    full_name: Mapped[str] = mapped_column(String(255), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    oauth_provider: Mapped[str | None] = mapped_column(
        String(20), nullable=True,
    )
    oauth_id: Mapped[str | None] = mapped_column(
        String(255), nullable=True,
    )
    is_verified: Mapped[bool] = mapped_column(
        Boolean, default=False, nullable=False,
    )
    avatar_url: Mapped[str | None] = mapped_column(
        String(500), nullable=True,
    )

    role: Mapped[str] = mapped_column(
        String(20), default="user", nullable=False,
    )

    failed_login_attempts: Mapped[int] = mapped_column(
        Integer, default=0, nullable=False,
    )
    locked_until: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True,
    )

    projects: Mapped[list] = relationship(
        "Project", back_populates="owner", lazy="noload",
        cascade="all, delete-orphan",
        foreign_keys="[Project.user_id]",
    )
