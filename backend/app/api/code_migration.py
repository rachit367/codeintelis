"""Code migration endpoints: trigger language-to-language migration, track progress, download output."""

import logging
from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException
from fastapi.responses import Response, StreamingResponse
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.core.security import get_current_user_id
from app.core.storage import blob_storage
from app.db.session import get_db
from app.models.project import Project, ProjectStatus
from app.models.code_migration import CodeMigrationReport, CodeMigrationStatus
from app.schemas.code_migration import (
    CodeMigrateRequest,
    CodeMigrationDetailResponse,
    CodeMigrationStatusResponse,
)
from app.services.code_migration_service import CodeMigrationService

logger = logging.getLogger("codeintelis")

router = APIRouter(prefix="/projects/{project_id}", tags=["Code Migration"])


async def _get_user_project(
    project_id: str, user_id: str, db: AsyncSession
) -> Project:
    result = await db.execute(
        select(Project).where(
            Project.id == project_id, Project.user_id == user_id
        )
    )
    project = result.scalar_one_or_none()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    return project


@router.post("/code-migrate", status_code=202)
async def trigger_code_migration(
    project_id: str,
    body: CodeMigrateRequest,
    background_tasks: BackgroundTasks = BackgroundTasks(),
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
):
    """Trigger language-to-language code migration for a project."""
    project = await _get_user_project(project_id, user_id, db)

    if project.status not in (ProjectStatus.ANALYZED, ProjectStatus.COMPLETED):
        raise HTTPException(
            status_code=400,
            detail="Project must be analyzed before code migration. Current status: "
            + project.status.value,
        )

    if body.target_language not in settings.SUPPORTED_MIGRATION_TARGETS:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported target language: {body.target_language}. "
            f"Supported: {', '.join(settings.SUPPORTED_MIGRATION_TARGETS)}",
        )

    source_language = body.source_language
    if not source_language and project.languages:
        source_language = max(project.languages, key=project.languages.get)

    if not source_language:
        raise HTTPException(
            status_code=400,
            detail="Could not determine source language. Please specify source_language.",
        )

    background_tasks.add_task(
        CodeMigrationService.run_code_migration,
        project_id,
        source_language,
        body.target_language,
    )

    return {
        "message": f"Code migration started: {source_language} -> {body.target_language}",
        "project_id": project_id,
        "source_language": source_language,
        "target_language": body.target_language,
        "status": "understanding",
    }


@router.get("/code-migration")
async def get_code_migration_report(
    project_id: str,
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
):
    """Get the full code migration report for a project."""
    await _get_user_project(project_id, user_id, db)

    result = await db.execute(
        select(CodeMigrationReport)
        .where(CodeMigrationReport.project_id == project_id)
        .order_by(CodeMigrationReport.created_at.desc())
    )
    report = result.scalar_one_or_none()

    if not report:
        raise HTTPException(
            status_code=404,
            detail="No code migration report found. Trigger code migration first.",
        )

    return CodeMigrationDetailResponse.model_validate(report)


@router.get("/code-migration/status")
async def get_code_migration_status(
    project_id: str,
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
):
    """Lightweight status poll for code migration progress."""
    await _get_user_project(project_id, user_id, db)

    result = await db.execute(
        select(CodeMigrationReport)
        .where(CodeMigrationReport.project_id == project_id)
        .order_by(CodeMigrationReport.created_at.desc())
    )
    report = result.scalar_one_or_none()

    if not report:
        raise HTTPException(
            status_code=404,
            detail="No code migration report found.",
        )

    return CodeMigrationStatusResponse.model_validate(report)


@router.get("/code-migration/files")
async def get_code_migration_files(
    project_id: str,
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
):
    """Get the migrated files for diff view."""
    await _get_user_project(project_id, user_id, db)

    result = await db.execute(
        select(CodeMigrationReport)
        .where(CodeMigrationReport.project_id == project_id)
        .order_by(CodeMigrationReport.created_at.desc())
    )
    report = result.scalar_one_or_none()

    if not report:
        raise HTTPException(status_code=404, detail="No code migration report found.")

    if not report.migrated_files:
        raise HTTPException(
            status_code=404,
            detail="Migration not yet complete — no migrated files available.",
        )

    return {"files": report.migrated_files}


@router.get("/code-migration/download")
async def download_code_migration(
    project_id: str,
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
):
    """Download the packaged migration output as a ZIP file."""
    await _get_user_project(project_id, user_id, db)

    result = await db.execute(
        select(CodeMigrationReport)
        .where(CodeMigrationReport.project_id == project_id)
        .order_by(CodeMigrationReport.created_at.desc())
    )
    report = result.scalar_one_or_none()

    if not report:
        raise HTTPException(status_code=404, detail="No code migration report found.")

    if not report.final_output_url:
        raise HTTPException(
            status_code=404,
            detail="Packaged output not ready yet. Check migration status.",
        )

    try:
        blob_key = report.final_output_url
        if blob_key.startswith("local://"):
            import aiofiles
            async def file_stream():
                async with aiofiles.open(blob_key.replace("local://", ""), "rb") as f:
                    while chunk := await f.read(8192):
                        yield chunk
            return StreamingResponse(
                file_stream(),
                media_type="application/zip",
                headers={"Content-Disposition": f"attachment; filename=migration-{project_id[:8]}.zip"},
            )
        else:
            zip_bytes = await blob_storage.download(blob_key)
            return Response(
                content=zip_bytes,
                media_type="application/zip",
                headers={"Content-Disposition": f"attachment; filename=migration-{project_id[:8]}.zip"},
            )
    except Exception as e:
        logger.error(f"Failed to download migration output: {e}")
        raise HTTPException(status_code=500, detail="Failed to download migration output.")
