"""Project endpoints: upload ZIP, list, detail."""

import os
import re
import logging
from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.core.security import get_current_user_id
from app.core.storage import blob_storage
from app.db.session import get_db
from app.models.project import Project, ProjectStatus
from app.models.project_language import ProjectLanguage
from app.schemas.project import (
    ProjectCreateResponse,
    ProjectDetailResponse,
    ProjectListResponse,
)
from app.services.ingestion_service import IngestionService

logger = logging.getLogger("codeintelis")

router = APIRouter(prefix="/projects", tags=["Projects"])


@router.post("/", response_model=ProjectCreateResponse, status_code=201)
async def upload_project(
    file: UploadFile = File(...),
    name: str = Form(...),
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
):
    """Upload a ZIP file to create a new project."""
    if not name or len(name) > 255 or not re.match(r"^[a-zA-Z0-9_\- .]+$", name):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Project name must be 1-255 characters: letters, numbers, spaces, hyphens, underscores, dots only",
        )

    if not file.filename or not file.filename.lower().endswith(".zip"):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Only .zip files are accepted",
        )

    max_bytes = settings.MAX_UPLOAD_SIZE_MB * 1024 * 1024
    chunks = []
    total_read = 0
    while True:
        chunk = await file.read(1024 * 1024)
        if not chunk:
            break
        total_read += len(chunk)
        if total_read > max_bytes:
            raise HTTPException(
                status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                detail=f"File exceeds maximum size of {settings.MAX_UPLOAD_SIZE_MB}MB",
            )
        chunks.append(chunk)
    contents = b"".join(chunks)

    safe_filename = os.path.basename(file.filename or "upload.zip")
    blob_name = f"{user_id}/{name}/{safe_filename}"
    blob_url = await blob_storage.upload(
        blob_name, contents, content_type="application/zip"
    )

    project = Project(
        user_id=user_id,
        name=name,
        blob_url=blob_url,
        total_size_bytes=len(contents),
    )
    db.add(project)
    await db.flush()
    await db.refresh(project)

    try:
        ingestion = IngestionService()
        metadata = await ingestion.quick_scan(contents)
        project.languages = metadata.get("languages")
        project.frameworks = metadata.get("frameworks")
        project.entry_points = metadata.get("entry_points")
        project.dependency_summary = metadata.get("dependency_summary")
        project.file_tree = metadata.get("file_tree")
        project.file_count = metadata.get("file_count", 0)

        langs = metadata.get("languages") or {}
        for lang_name, count in langs.items():
            db.add(ProjectLanguage(
                project_id=project.id,
                language=lang_name,
                file_count=count if isinstance(count, int) else 0,
            ))
        await db.flush()
    except Exception as e:
        logger.error(f"Quick scan failed for project {project.id}: {e}")

    await db.commit()
    return project


@router.get("/", response_model=ProjectListResponse)
async def list_projects(
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
):
    """List all projects for the current user."""
    result = await db.execute(
        select(Project)
        .where(Project.user_id == user_id)
        .order_by(Project.created_at.desc())
    )
    projects = result.scalars().all()
    return ProjectListResponse(projects=projects, total=len(projects))


@router.get("/{project_id}", response_model=ProjectDetailResponse)
async def get_project(
    project_id: str,
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
):
    """Get detailed project information."""
    result = await db.execute(
        select(Project).where(
            Project.id == project_id, Project.user_id == user_id
        )
    )
    project = result.scalar_one_or_none()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    return project
