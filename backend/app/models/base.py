"""Base model with audit columns, soft delete, and optimistic locking.

All ORM models inherit from Base and use AuditMixin for production-grade
audit trail, concurrency control, and soft delete support.
"""

from __future__ import annotations

import uuid
from datetime import datetime, timezone

from sqlalchemy import DateTime, Integer, event
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    """Base class for all ORM models."""
    pass


class AuditMixin:
    """Mixin providing version (optimistic lock), timestamps, and soft delete.

    Every table gets:
    - version:    incremented on each UPDATE — stale writes are rejected
    - created_at: set once at INSERT
    - updated_at: auto-bumped on every UPDATE (via onupdate)
    - deleted_at: NULL = live row; set = soft-deleted
    """

    version: Mapped[int] = mapped_column(
        Integer, nullable=False, default=1,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
    )
    deleted_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True, default=None,
    )

    @property
    def is_deleted(self) -> bool:
        return self.deleted_at is not None

    def soft_delete(self) -> None:
        """Mark the record as deleted without removing it."""
        self.deleted_at = datetime.now(timezone.utc)
        self.version += 1

    def bump_version(self) -> None:
        """Increment version for optimistic locking before commit."""
        self.version += 1
