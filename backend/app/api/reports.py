"""PDF Report endpoints — serves cached LLM-generated reports and on-demand generation."""

import logging
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import get_current_user_id
from app.db.session import get_db
from app.models.project import Project
from app.models.migration_report import MigrationReport
from app.services.report_service import ReportGenerationService

logger = logging.getLogger("codeintelis")

router = APIRouter(prefix="/projects/{project_id}", tags=["Reports"])


class ReportRequest(BaseModel):
    report_type: str


class ReportResponse(BaseModel):
    markdown: str
    project_name: str
    report_type: str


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


@router.post("/generate-pdf-report", response_model=ReportResponse)
async def generate_pdf_report(
    project_id: str,
    body: ReportRequest,
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
):
    """Get the cached PDF report or generate one on demand.

    Returns structured markdown that the frontend renders into a PDF.
    Reports are pre-generated during analysis/migration pipelines, so
    this endpoint typically just serves the cached version instantly.
    """
    project = await _get_user_project(project_id, user_id, db)

    try:
        if body.report_type == "analysis":
            if project.pdf_report_markdown:
                return ReportResponse(
                    markdown=project.pdf_report_markdown,
                    project_name=project.name,
                    report_type="analysis",
                )
            markdown = await ReportGenerationService.generate_analysis_report(project_id)
            project.pdf_report_markdown = markdown
            await db.commit()
            return ReportResponse(
                markdown=markdown,
                project_name=project.name,
                report_type="analysis",
            )

        elif body.report_type == "migration":
            result = await db.execute(
                select(MigrationReport)
                .where(MigrationReport.project_id == project_id)
                .order_by(MigrationReport.created_at.desc())
            )
            migration = result.scalar_one_or_none()

            if migration and migration.pdf_report_markdown:
                return ReportResponse(
                    markdown=migration.pdf_report_markdown,
                    project_name=project.name,
                    report_type="migration",
                )
            markdown = await ReportGenerationService.generate_migration_report(project_id)
            if migration:
                migration.pdf_report_markdown = markdown
                await db.commit()
            return ReportResponse(
                markdown=markdown,
                project_name=project.name,
                report_type="migration",
            )

        else:
            raise HTTPException(
                status_code=400,
                detail=f"Invalid report_type: {body.report_type}. Must be 'analysis' or 'migration'.",
            )

    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        logger.error(f"Report generation failed for project {project_id}: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Report generation failed: {str(e)}",
        )
