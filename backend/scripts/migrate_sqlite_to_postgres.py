"""Migrate data from SQLite to PostgreSQL.

Usage:
    cd backend
    python scripts/migrate_sqlite_to_postgres.py

Prereqs:
    1. PostgreSQL running with empty 'codeintelis' database
    2. Run `alembic upgrade head` first to create the schema
    3. Set DATABASE_URL in .env to point to PostgreSQL
"""

import asyncio
import json
import sqlite3
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.config import settings
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from sqlalchemy.pool import NullPool
from sqlalchemy import text


SQLITE_PATH = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
    "codemigrate.db",
)


def read_sqlite():
    """Read all data from SQLite."""
    if not os.path.exists(SQLITE_PATH):
        print(f"SQLite database not found at {SQLITE_PATH}")
        sys.exit(1)

    conn = sqlite3.connect(SQLITE_PATH)
    conn.row_factory = sqlite3.Row
    cur = conn.cursor()

    data = {}

    cur.execute("SELECT * FROM users")
    data["users"] = [dict(row) for row in cur.fetchall()]
    print(f"  users: {len(data['users'])} rows")

    cur.execute("SELECT * FROM projects")
    data["projects"] = [dict(row) for row in cur.fetchall()]
    print(f"  projects: {len(data['projects'])} rows")

    cur.execute("SELECT * FROM file_analyses")
    data["file_analyses"] = [dict(row) for row in cur.fetchall()]
    print(f"  file_analyses: {len(data['file_analyses'])} rows")

    cur.execute("SELECT * FROM migration_reports")
    data["migration_reports"] = [dict(row) for row in cur.fetchall()]
    print(f"  migration_reports: {len(data['migration_reports'])} rows")

    conn.close()
    return data


def parse_dt(value):
    """Parse a datetime string from SQLite into a Python datetime."""
    from datetime import datetime as dt, timezone
    if value is None:
        return None
    if isinstance(value, dt):
        return value
    for fmt in ("%Y-%m-%d %H:%M:%S.%f", "%Y-%m-%d %H:%M:%S", "%Y-%m-%dT%H:%M:%S.%f", "%Y-%m-%dT%H:%M:%S"):
        try:
            return dt.strptime(value, fmt).replace(tzinfo=timezone.utc)
        except ValueError:
            continue
    return None


def parse_json_field(value):
    """Parse a JSON string from SQLite into a Python object."""
    if value is None:
        return None
    if isinstance(value, (dict, list)):
        return value
    try:
        return json.loads(value)
    except (json.JSONDecodeError, TypeError):
        return None


async def write_postgres(data: dict):
    """Write all data to PostgreSQL."""
    pg_url = settings.EFFECTIVE_DATABASE_URL
    if not pg_url.startswith("postgresql"):
        print(f"DATABASE_URL must point to PostgreSQL, got: {pg_url[:30]}...")
        sys.exit(1)

    engine = create_async_engine(pg_url, poolclass=NullPool)
    session_factory = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

    async with session_factory() as db:
        try:
            for user in data["users"]:
                await db.execute(text("""
                    INSERT INTO users (id, email, hashed_password, full_name, is_active, version, created_at, updated_at)
                    VALUES (:id, :email, :hashed_password, :full_name, :is_active, 1, :created_at, COALESCE(:created_at, now()))
                    ON CONFLICT (id) DO NOTHING
                """), {
                    "id": user["id"],
                    "email": user["email"],
                    "hashed_password": user["hashed_password"],
                    "full_name": user["full_name"],
                    "is_active": bool(user.get("is_active", True)),
                    "created_at": parse_dt(user.get("created_at")),
                })
            print(f"  Migrated {len(data['users'])} users")

            for proj in data["projects"]:
                languages = parse_json_field(proj.get("languages"))
                await db.execute(text("""
                    INSERT INTO projects (
                        id, user_id, name, status, blob_url, file_count, total_size_bytes,
                        languages, frameworks, entry_points, dependency_summary, file_tree,
                        architecture_summary, dependency_graph, risk_assessment,
                        pdf_report_markdown, created_by, version, created_at, updated_at
                    ) VALUES (
                        :id, :user_id, :name, :status, :blob_url, :file_count, :total_size_bytes,
                        :languages, :frameworks, :entry_points, :dependency_summary, :file_tree,
                        :architecture_summary, :dependency_graph, :risk_assessment,
                        :pdf_report_markdown, :user_id, 1, :created_at, COALESCE(:updated_at, now())
                    ) ON CONFLICT (id) DO NOTHING
                """), {
                    "id": proj["id"],
                    "user_id": proj["user_id"],
                    "name": proj["name"],
                    "status": proj.get("status", "uploaded").lower(),
                    "blob_url": proj.get("blob_url"),
                    "file_count": proj.get("file_count", 0),
                    "total_size_bytes": proj.get("total_size_bytes", 0),
                    "languages": json.dumps(languages) if languages else None,
                    "frameworks": json.dumps(parse_json_field(proj.get("frameworks"))) if proj.get("frameworks") else None,
                    "entry_points": json.dumps(parse_json_field(proj.get("entry_points"))) if proj.get("entry_points") else None,
                    "dependency_summary": json.dumps(parse_json_field(proj.get("dependency_summary"))) if proj.get("dependency_summary") else None,
                    "file_tree": json.dumps(parse_json_field(proj.get("file_tree"))) if proj.get("file_tree") else None,
                    "architecture_summary": json.dumps(parse_json_field(proj.get("architecture_summary"))) if proj.get("architecture_summary") else None,
                    "dependency_graph": json.dumps(parse_json_field(proj.get("dependency_graph"))) if proj.get("dependency_graph") else None,
                    "risk_assessment": json.dumps(parse_json_field(proj.get("risk_assessment"))) if proj.get("risk_assessment") else None,
                    "pdf_report_markdown": proj.get("pdf_report_markdown"),
                    "created_at": parse_dt(proj.get("created_at")),
                    "updated_at": parse_dt(proj.get("updated_at")),
                })

                if languages and isinstance(languages, dict):
                    for lang, count in languages.items():
                        await db.execute(text("""
                            INSERT INTO project_languages (id, project_id, language, file_count)
                            VALUES (gen_random_uuid(), :project_id, :language, :file_count)
                            ON CONFLICT (project_id, language) DO NOTHING
                        """), {
                            "project_id": proj["id"],
                            "language": lang,
                            "file_count": count if isinstance(count, int) else 0,
                        })

            print(f"  Migrated {len(data['projects'])} projects")

            for fa in data["file_analyses"]:
                await db.execute(text("""
                    INSERT INTO file_analyses (
                        id, project_id, file_path, language, summary, layer,
                        functions, classes, dependencies, external_integrations, risks,
                        raw_llm_response, content_hash, version, created_at, updated_at
                    ) VALUES (
                        :id, :project_id, :file_path, :language, :summary, :layer,
                        :functions, :classes, :dependencies, :external_integrations, :risks,
                        :raw_llm_response, :content_hash, 1, :created_at, COALESCE(:created_at, now())
                    ) ON CONFLICT (id) DO NOTHING
                """), {
                    "id": fa["id"],
                    "project_id": fa["project_id"],
                    "file_path": fa["file_path"],
                    "language": fa.get("language"),
                    "summary": fa.get("summary"),
                    "layer": fa.get("layer", "unknown"),
                    "functions": json.dumps(parse_json_field(fa.get("functions"))) if fa.get("functions") else None,
                    "classes": json.dumps(parse_json_field(fa.get("classes"))) if fa.get("classes") else None,
                    "dependencies": json.dumps(parse_json_field(fa.get("dependencies"))) if fa.get("dependencies") else None,
                    "external_integrations": json.dumps(parse_json_field(fa.get("external_integrations"))) if fa.get("external_integrations") else None,
                    "risks": json.dumps(parse_json_field(fa.get("risks"))) if fa.get("risks") else None,
                    "raw_llm_response": fa.get("raw_llm_response"),
                    "content_hash": fa.get("content_hash"),
                    "created_at": parse_dt(fa.get("created_at")),
                })
            print(f"  Migrated {len(data['file_analyses'])} file analyses")

            for mr in data["migration_reports"]:
                await db.execute(text("""
                    INSERT INTO migration_reports (
                        id, project_id, strategy_type, status,
                        report_data, architecture_diagram, deployment_plan, cost_estimate,
                        service_decomposition, migration_phases, risks, timeline,
                        ci_cd_plan, monitoring_plan, security_plan, pdf_report_markdown,
                        version, created_at, updated_at
                    ) VALUES (
                        :id, :project_id, :strategy_type, :status,
                        :report_data, :architecture_diagram, :deployment_plan, :cost_estimate,
                        :service_decomposition, :migration_phases, :risks, :timeline,
                        :ci_cd_plan, :monitoring_plan, :security_plan, :pdf_report_markdown,
                        1, :created_at, COALESCE(:created_at, now())
                    ) ON CONFLICT (id) DO NOTHING
                """), {
                    "id": mr["id"],
                    "project_id": mr["project_id"],
                    "strategy_type": mr.get("strategy_type", "lift_shift").lower(),
                    "status": mr.get("status", "pending").lower(),
                    "report_data": json.dumps(parse_json_field(mr.get("report_data"))) if mr.get("report_data") else None,
                    "architecture_diagram": mr.get("architecture_diagram"),
                    "deployment_plan": json.dumps(parse_json_field(mr.get("deployment_plan"))) if mr.get("deployment_plan") else None,
                    "cost_estimate": json.dumps(parse_json_field(mr.get("cost_estimate"))) if mr.get("cost_estimate") else None,
                    "service_decomposition": json.dumps(parse_json_field(mr.get("service_decomposition"))) if mr.get("service_decomposition") else None,
                    "migration_phases": json.dumps(parse_json_field(mr.get("migration_phases"))) if mr.get("migration_phases") else None,
                    "risks": json.dumps(parse_json_field(mr.get("risks"))) if mr.get("risks") else None,
                    "timeline": json.dumps(parse_json_field(mr.get("timeline"))) if mr.get("timeline") else None,
                    "ci_cd_plan": json.dumps(parse_json_field(mr.get("ci_cd_plan"))) if mr.get("ci_cd_plan") else None,
                    "monitoring_plan": json.dumps(parse_json_field(mr.get("monitoring_plan"))) if mr.get("monitoring_plan") else None,
                    "security_plan": json.dumps(parse_json_field(mr.get("security_plan"))) if mr.get("security_plan") else None,
                    "pdf_report_markdown": mr.get("pdf_report_markdown"),
                    "created_at": parse_dt(mr.get("created_at")),
                })
            print(f"  Migrated {len(data['migration_reports'])} migration reports")

            await db.commit()
            print("\nMigration completed successfully!")

        except Exception as e:
            await db.rollback()
            print(f"\nMigration FAILED: {e}")
            raise

    await engine.dispose()


async def main():
    print("=" * 60)
    print("SQLite -> PostgreSQL Data Migration")
    print("=" * 60)
    print(f"\nSource: {SQLITE_PATH}")
    print(f"Target: {settings.EFFECTIVE_DATABASE_URL[:50]}...")
    print()

    print("Reading SQLite data...")
    data = read_sqlite()

    print("\nWriting to PostgreSQL...")
    await write_postgres(data)


if __name__ == "__main__":
    asyncio.run(main())
