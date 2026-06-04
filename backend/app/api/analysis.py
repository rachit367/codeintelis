"""Analysis endpoints: trigger analysis, get report, get dependency graph."""

import logging
from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import get_current_user_id
from app.core.storage import blob_storage
from app.db.session import get_db
from app.models.project import Project, ProjectStatus
from app.models.file_analysis import FileAnalysis
from app.schemas.analysis import (
    AnalysisReportResponse,
    AnalyzeRequest,
    DependencyGraphResponse,
    FileAnalysisResponse,
    ExplainEntityRequest,
    ExplainEntityResponse,
)
from app.services.analysis_service import AnalysisService
from app.services.ingestion_service import IngestionService
from app.agents.orchestrator import AgentOrchestrator
import aiofiles

logger = logging.getLogger("codeintelis")

router = APIRouter(prefix="/projects/{project_id}", tags=["Analysis"])


async def _get_user_project(
    project_id: str, user_id: str, db: AsyncSession
) -> Project:
    """Helper to fetch a project owned by the current user."""
    result = await db.execute(
        select(Project).where(
            Project.id == project_id, Project.user_id == user_id
        )
    )
    project = result.scalar_one_or_none()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    return project


@router.post("/analyze")
async def trigger_analysis(
    project_id: str,
    body: AnalyzeRequest = AnalyzeRequest(),
    background_tasks: BackgroundTasks = BackgroundTasks(),
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
):
    """Trigger async code analysis for a project."""
    project = await _get_user_project(project_id, user_id, db)

    if project.status == ProjectStatus.ANALYZING:
        raise HTTPException(status_code=409, detail="Analysis already in progress")

    project.status = ProjectStatus.ANALYZING
    await db.commit()

    background_tasks.add_task(
        AnalysisService.run_full_analysis, project_id, body.force_reanalyze
    )

    return {
        "message": "Analysis started",
        "project_id": project_id,
        "status": "analyzing",
    }


@router.get("/analysis", response_model=AnalysisReportResponse)
async def get_analysis_report(
    project_id: str,
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
):
    """Get the full analysis report for a project."""
    project = await _get_user_project(project_id, user_id, db)

    result = await db.execute(
        select(FileAnalysis).where(FileAnalysis.project_id == project_id)
    )
    file_analyses = result.scalars().all()

    return AnalysisReportResponse(
        project_id=project.id,
        project_name=project.name,
        status=project.status.value,
        file_count=project.file_count,
        languages=project.languages,
        frameworks=project.frameworks,
        entry_points=project.entry_points,
        architecture_summary=project.architecture_summary,
        dependency_graph=project.dependency_graph,
        risk_assessment=project.risk_assessment,
        file_analyses=[
            FileAnalysisResponse.model_validate(fa) for fa in file_analyses
        ],
    )


@router.get("/analysis/files", response_model=list[FileAnalysisResponse])
async def get_file_analyses(
    project_id: str,
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
):
    """Get per-file analysis results."""
    await _get_user_project(project_id, user_id, db)

    result = await db.execute(
        select(FileAnalysis)
        .where(FileAnalysis.project_id == project_id)
        .order_by(FileAnalysis.file_path)
    )
    return [
        FileAnalysisResponse.model_validate(fa) for fa in result.scalars().all()
    ]


@router.get("/analysis/file-content")
async def get_file_content(
    project_id: str,
    file_path: str,
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
):
    """Retrieve raw file content from the project zip archive for IDE view."""
    project = await _get_user_project(project_id, user_id, db)
    blob_name = project.blob_url
    if blob_name and blob_name.startswith("local://"):
        async with aiofiles.open(blob_name.replace("local://", ""), "rb") as f:
            zip_bytes = await f.read()
    else:
        parts = blob_name.split(f"/{project.user_id}/")
        blob_key = f"{project.user_id}/{parts[-1]}" if len(parts) > 1 else blob_name
        zip_bytes = await blob_storage.download(blob_key)

    ingestion = IngestionService()
    files = ingestion.extract_files_for_analysis(zip_bytes)
    clean_path = file_path.replace("\\", "/")
    target_file = next((f for f in files if f["path"] == clean_path), None)
    if not target_file:
        raise HTTPException(status_code=404, detail="File not found in project")

    return {"file_path": file_path, "content": target_file["content"]}


@router.get("/analysis/dependency-graph", response_model=DependencyGraphResponse)
async def get_dependency_graph(
    project_id: str,
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
):
    """Get the dependency graph for a project."""
    project = await _get_user_project(project_id, user_id, db)

    if not project.dependency_graph:
        raise HTTPException(
            status_code=404,
            detail="Dependency graph not yet generated. Run analysis first.",
        )

    return DependencyGraphResponse(
        nodes=project.dependency_graph.get("nodes", []),
        edges=project.dependency_graph.get("edges", []),
    )


@router.post("/analysis/explain-entity", response_model=ExplainEntityResponse)
async def explain_entity(
    project_id: str,
    body: ExplainEntityRequest,
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
):
    """Serve pre-generated explanation from DB cache (instant), or generate on-demand as fallback."""
    project = await _get_user_project(project_id, user_id, db)

    cache_result = await db.execute(
        select(FileAnalysis).where(
            FileAnalysis.project_id == project_id,
            FileAnalysis.file_path == body.file_path,
        )
    )
    file_analysis = cache_result.scalars().first()

    if file_analysis:
        entities = file_analysis.functions if body.entity_type == "function" else file_analysis.classes
        for entity in (entities or []):
            if entity.get("name") == body.entity_name and entity.get("explanation_blocks"):
                logger.info(f"Serving cached explanation for {body.entity_name}")
                return ExplainEntityResponse(
                    entity_name=body.entity_name,
                    full_code_snippet=entity.get("full_code_snippet", ""),
                    explanation_blocks=entity.get("explanation_blocks", []),
                )

    logger.info(f"Cache miss for {body.entity_name} — generating on-demand")
    blob_name = project.blob_url
    if blob_name and blob_name.startswith("local://"):
        async with aiofiles.open(blob_name.replace("local://", ""), "rb") as f:
            zip_bytes = await f.read()
    else:
        parts = blob_name.split(f"/{project.user_id}/")
        blob_key = f"{project.user_id}/{parts[-1]}" if len(parts) > 1 else blob_name
        zip_bytes = await blob_storage.download(blob_key)

    ingestion = IngestionService()
    files = ingestion.extract_files_for_analysis(zip_bytes)
    target_file = next((f for f in files if f["path"] == body.file_path), None)
    if not target_file:
        raise HTTPException(status_code=404, detail=f"File {body.file_path} not found in project")

    orchestrator = AgentOrchestrator()
    result = await orchestrator.explain_code_entity(
        file_path=body.file_path,
        code=target_file["content"],
        entity_type=body.entity_type,
        entity_name=body.entity_name,
    )

    if "error" in result:
        raise HTTPException(status_code=500, detail=result["error"])

    try:
        return ExplainEntityResponse.model_validate(result)
    except Exception as e:
        logger.error(f"Explanation format mismatch. Raw result: {result}. Error: {e}")
        raise HTTPException(status_code=500, detail="Failed to format explanation correctly")


