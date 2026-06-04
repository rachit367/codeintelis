"""Auth upgrade — OAuth, refresh tokens, RBAC, brute-force protection.

Revision ID: 002_auth_upgrade
Revises: 001_initial
Create Date: 2026-04-05
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "002_auth_upgrade"
down_revision: Union[str, None] = "001_initial"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.alter_column("users", "hashed_password", nullable=True)

    op.add_column("users", sa.Column("oauth_provider", sa.String(20), nullable=True))
    op.add_column("users", sa.Column("oauth_id", sa.String(255), nullable=True))
    op.add_column("users", sa.Column("is_verified", sa.Boolean(), nullable=False, server_default="false"))
    op.add_column("users", sa.Column("role", sa.String(20), nullable=False, server_default="user"))
    op.add_column("users", sa.Column("avatar_url", sa.String(500), nullable=True))
    op.add_column("users", sa.Column("failed_login_attempts", sa.Integer(), nullable=False, server_default="0"))
    op.add_column("users", sa.Column("locked_until", sa.DateTime(timezone=True), nullable=True))

    op.create_unique_constraint("uq_user_oauth", "users", ["oauth_provider", "oauth_id"])

    op.execute("UPDATE users SET is_verified = true")

    op.execute("""
        CREATE TABLE refresh_tokens (
            id              VARCHAR(36) PRIMARY KEY,
            user_id         VARCHAR(36) NOT NULL REFERENCES users(id) ON DELETE CASCADE,
            token_hash      VARCHAR(255) NOT NULL UNIQUE,
            expires_at      TIMESTAMPTZ NOT NULL,
            revoked         BOOLEAN NOT NULL DEFAULT false,
            replaced_by     VARCHAR(36),
            version         INTEGER NOT NULL DEFAULT 1,
            created_at      TIMESTAMPTZ NOT NULL DEFAULT now(),
            updated_at      TIMESTAMPTZ NOT NULL DEFAULT now(),
            deleted_at      TIMESTAMPTZ
        )
    """)

    op.create_index("ix_refresh_tokens_user_id", "refresh_tokens", ["user_id"])
    op.create_index("ix_refresh_tokens_expires_at", "refresh_tokens", ["expires_at"])

    op.execute("""
        CREATE OR REPLACE FUNCTION update_updated_at_column()
        RETURNS TRIGGER AS $$
        BEGIN
            NEW.updated_at = now();
            RETURN NEW;
        END;
        $$ language 'plpgsql'
    """)
    op.execute("""
        CREATE TRIGGER update_refresh_tokens_updated_at
        BEFORE UPDATE ON refresh_tokens
        FOR EACH ROW EXECUTE FUNCTION update_updated_at_column()
    """)


def downgrade() -> None:
    op.execute("DROP TRIGGER IF EXISTS update_refresh_tokens_updated_at ON refresh_tokens")
    op.drop_index("ix_refresh_tokens_expires_at")
    op.drop_index("ix_refresh_tokens_user_id")
    op.drop_table("refresh_tokens")

    op.drop_constraint("uq_user_oauth", "users", type_="unique")
    op.drop_column("users", "locked_until")
    op.drop_column("users", "failed_login_attempts")
    op.drop_column("users", "avatar_url")
    op.drop_column("users", "role")
    op.drop_column("users", "is_verified")
    op.drop_column("users", "oauth_id")
    op.drop_column("users", "oauth_provider")

    op.alter_column("users", "hashed_password", nullable=False)
