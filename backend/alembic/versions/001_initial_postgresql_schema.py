"""Initial PostgreSQL schema — full production tables with indexes and triggers.

Revision ID: 001_initial
Revises: None
Create Date: 2026-04-05
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "001_initial"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.execute("CREATE TYPE project_status AS ENUM ('uploaded','analyzing','analyzed','migrating','completed','failed')")
    op.execute("CREATE TYPE migration_strategy_type AS ENUM ('lift_shift','microservices')")
    op.execute("CREATE TYPE migration_status AS ENUM ('pending','generating','completed','failed')")

    op.execute("""
        CREATE TABLE users (
            id              VARCHAR(36) PRIMARY KEY,
            email           VARCHAR(255) NOT NULL UNIQUE,
            hashed_password VARCHAR(255) NOT NULL,
            full_name       VARCHAR(255) NOT NULL,
            is_active       BOOLEAN NOT NULL DEFAULT TRUE,
            version         INTEGER NOT NULL DEFAULT 1,
            created_at      TIMESTAMPTZ NOT NULL DEFAULT now(),
            updated_at      TIMESTAMPTZ NOT NULL DEFAULT now(),
            deleted_at      TIMESTAMPTZ
        )
    """)

    op.execute("""
        CREATE TABLE projects (
            id                    VARCHAR(36) PRIMARY KEY,
            user_id               VARCHAR(36) NOT NULL REFERENCES users(id) ON DELETE CASCADE,
            name                  VARCHAR(255) NOT NULL,
            status                project_status NOT NULL DEFAULT 'uploaded',
            blob_url              TEXT,
            file_count            INTEGER NOT NULL DEFAULT 0,
            total_size_bytes      BIGINT NOT NULL DEFAULT 0,
            languages             JSONB,
            frameworks            JSONB,
            entry_points          JSONB,
            dependency_summary    JSONB,
            file_tree             JSONB,
            architecture_summary  JSONB,
            dependency_graph      JSONB,
            risk_assessment       JSONB,
            pdf_report_markdown   TEXT,
            created_by            VARCHAR(36) REFERENCES users(id),
            version               INTEGER NOT NULL DEFAULT 1,
            created_at            TIMESTAMPTZ NOT NULL DEFAULT now(),
            updated_at            TIMESTAMPTZ NOT NULL DEFAULT now(),
            deleted_at            TIMESTAMPTZ
        )
    """)

    op.execute("""
        CREATE TABLE project_languages (
            id          VARCHAR(36) PRIMARY KEY,
            project_id  VARCHAR(36) NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
            language    VARCHAR(100) NOT NULL,
            file_count  INTEGER NOT NULL DEFAULT 0,
            CONSTRAINT uq_project_language UNIQUE (project_id, language)
        )
    """)

    op.execute("""
        CREATE TABLE file_analyses (
            id                    VARCHAR(36) PRIMARY KEY,
            project_id            VARCHAR(36) NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
            file_path             TEXT NOT NULL,
            language              VARCHAR(50),
            summary               TEXT,
            layer                 VARCHAR(50) DEFAULT 'unknown',
            functions             JSONB,
            classes               JSONB,
            dependencies          JSONB,
            external_integrations JSONB,
            risks                 JSONB,
            raw_llm_response      TEXT,
            content_hash          VARCHAR(64),
            version               INTEGER NOT NULL DEFAULT 1,
            created_at            TIMESTAMPTZ NOT NULL DEFAULT now(),
            updated_at            TIMESTAMPTZ NOT NULL DEFAULT now(),
            deleted_at            TIMESTAMPTZ
        )
    """)

    op.execute("""
        CREATE TABLE migration_reports (
            id                    VARCHAR(36) PRIMARY KEY,
            project_id            VARCHAR(36) NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
            strategy_type         migration_strategy_type NOT NULL,
            status                migration_status NOT NULL DEFAULT 'pending',
            report_data           JSONB,
            architecture_diagram  TEXT,
            deployment_plan       JSONB,
            cost_estimate         JSONB,
            service_decomposition JSONB,
            migration_phases      JSONB,
            risks                 JSONB,
            timeline              JSONB,
            ci_cd_plan            JSONB,
            monitoring_plan       JSONB,
            security_plan         JSONB,
            pdf_report_markdown   TEXT,
            version               INTEGER NOT NULL DEFAULT 1,
            created_at            TIMESTAMPTZ NOT NULL DEFAULT now(),
            updated_at            TIMESTAMPTZ NOT NULL DEFAULT now(),
            deleted_at            TIMESTAMPTZ
        )
    """)

    op.execute("""
        CREATE TABLE audit_log (
            id              VARCHAR(36) PRIMARY KEY,
            table_name      VARCHAR(100) NOT NULL,
            record_id       VARCHAR(36) NOT NULL,
            action          VARCHAR(20) NOT NULL,
            changed_fields  JSONB,
            actor_id        VARCHAR(36) REFERENCES users(id),
            ip_address      TEXT,
            created_at      TIMESTAMPTZ NOT NULL DEFAULT now()
        )
    """)

    op.execute("CREATE INDEX ix_projects_user_id ON projects (user_id)")
    op.execute("CREATE INDEX ix_projects_status ON projects (status)")
    op.execute("CREATE INDEX ix_project_languages_project ON project_languages (project_id)")
    op.execute("CREATE INDEX ix_project_languages_lang ON project_languages (language)")
    op.execute("CREATE INDEX ix_file_analyses_project_id ON file_analyses (project_id)")
    op.execute("CREATE INDEX ix_file_analyses_content_hash ON file_analyses (content_hash)")
    op.execute("CREATE INDEX ix_file_analyses_project_path ON file_analyses (project_id, file_path)")
    op.execute("CREATE INDEX ix_file_analyses_project_hash ON file_analyses (project_id, content_hash)")
    op.execute("CREATE INDEX ix_migration_reports_project_id ON migration_reports (project_id)")
    op.execute("CREATE INDEX ix_audit_log_record ON audit_log (table_name, record_id)")
    op.execute("CREATE INDEX ix_audit_log_actor ON audit_log (actor_id)")

    op.execute("""
        CREATE OR REPLACE FUNCTION update_updated_at_column()
        RETURNS TRIGGER AS $$
        BEGIN
            NEW.updated_at = now();
            RETURN NEW;
        END;
        $$ language 'plpgsql'
    """)

    for table in ["users", "projects", "file_analyses", "migration_reports"]:
        op.execute(f"""
            CREATE TRIGGER tr_{table}_updated_at
                BEFORE UPDATE ON {table}
                FOR EACH ROW EXECUTE FUNCTION update_updated_at_column()
        """)


def downgrade() -> None:
    for table in ["migration_reports", "file_analyses", "projects", "users"]:
        op.execute(f"DROP TRIGGER IF EXISTS tr_{table}_updated_at ON {table}")
    op.execute("DROP FUNCTION IF EXISTS update_updated_at_column()")

    op.execute("DROP TABLE IF EXISTS audit_log")
    op.execute("DROP TABLE IF EXISTS migration_reports")
    op.execute("DROP TABLE IF EXISTS file_analyses")
    op.execute("DROP TABLE IF EXISTS project_languages")
    op.execute("DROP TABLE IF EXISTS projects")
    op.execute("DROP TABLE IF EXISTS users")

    op.execute("DROP TYPE IF EXISTS migration_status")
    op.execute("DROP TYPE IF EXISTS migration_strategy_type")
    op.execute("DROP TYPE IF EXISTS project_status")
