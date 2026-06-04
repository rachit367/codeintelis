"""Migration endpoints: trigger migration, get report."""

import logging
from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import get_current_user_id
from app.db.session import get_db
from app.models.project import Project, ProjectStatus
from app.models.migration_report import MigrationReport, MigrationStatus
from app.schemas.migration import MigrateRequest, MigrationReportResponse
from app.services.migration_service import MigrationService

logger = logging.getLogger("codeintelis")

router = APIRouter(prefix="/projects/{project_id}", tags=["Migration"])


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


@router.post("/migrate")
async def trigger_migration(
    project_id: str,
    body: MigrateRequest,
    background_tasks: BackgroundTasks = BackgroundTasks(),
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
):
    """Trigger migration plan generation for a project."""
    project = await _get_user_project(project_id, user_id, db)

    if project.status != ProjectStatus.ANALYZED:
        raise HTTPException(
            status_code=400,
            detail="Project must be analyzed before migration. Current status: "
            + project.status.value,
        )

    project.status = ProjectStatus.MIGRATING
    await db.commit()

    background_tasks.add_task(
        MigrationService.generate_migration_plan,
        project_id,
        body.strategy,
    )

    return {
        "message": f"Migration plan generation started ({body.strategy})",
        "project_id": project_id,
        "strategy": body.strategy,
        "status": "migrating",
    }


@router.get("/migration", response_model=MigrationReportResponse)
async def get_migration_report(
    project_id: str,
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
):
    """Get the migration report for a project."""
    project = await _get_user_project(project_id, user_id, db)

    result = await db.execute(
        select(MigrationReport)
        .where(MigrationReport.project_id == project_id)
        .order_by(MigrationReport.created_at.desc())
    )
    report = result.scalar_one_or_none()

    if not report:
        raise HTTPException(
            status_code=404,
            detail="No migration report found. Trigger migration first.",
        )

    resp = MigrationReportResponse.model_validate(report)
    resp.project_name = project.name
    return resp
