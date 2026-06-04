"""Analysis Service — orchestrates the full code analysis pipeline.

Refactored to use the Agent-based orchestrator (OpenAI Agents SDK).
"""

import json
import logging
import asyncio
from typing import Any

from app.utils.cache import compute_content_hash, get_cached_analysis
from app.agents.orchestrator import AgentOrchestrator
from app.core.storage import blob_storage
from app.db.session import background_session_factory
from app.models.file_analysis import FileAnalysis
from app.models.project import Project, ProjectStatus
from app.services.ingestion_service import IngestionService
from sqlalchemy import delete as sa_delete, select

logger = logging.getLogger("codeintelis.services")


class AnalysisService:
    """End-to-end analysis pipeline: ingest → analyze → architecture → risk."""

    @staticmethod
    async def run_full_analysis(project_id: str, force: bool = False) -> None:
        """Run the complete analysis pipeline as a background task.

        Pipeline:
          1. Download ZIP from blob storage
          2. Extract source files
          3. Per-file AI analysis (parallelized, cached)
          4. Build dependency graph
          5. Extract architecture
          6. Assess risks
          7. Update project record
        """
        async with background_session_factory() as db:
            try:
                result = await db.execute(
                    select(Project).where(Project.id == project_id)
                )
                project = result.scalar_one_or_none()
                if not project:
                    logger.error(f"Project {project_id} not found")
                    return

                logger.info(f"Starting analysis for project '{project.name}' ({project_id})")

                blob_name = project.blob_url
                if blob_name and blob_name.startswith("local://"):
                    import aiofiles
                    async with aiofiles.open(blob_name.replace("local://", ""), "rb") as f:
                        zip_bytes = await f.read()
                else:
                    parts = blob_name.split(f"/{project.user_id}/")
                    blob_key = f"{project.user_id}/{parts[-1]}" if len(parts) > 1 else blob_name
                    zip_bytes = await blob_storage.download(blob_key)

                ingestion = IngestionService()
                files = ingestion.extract_files_for_analysis(zip_bytes)
                logger.info(f"Extracted {len(files)} analyzable files")

                if not files:
                    project.status = ProjectStatus.ANALYZED
                    await db.commit()
                    logger.warning(f"No analyzable files found in project {project_id}")
                    return

                orchestrator = AgentOrchestrator()
                result_map: dict[str, dict] = {}
                cached_hashes: set[str] = set()

                file_hash_map: dict[str, str] = {}
                for f in files:
                    file_hash_map[f["path"]] = compute_content_hash(f["content"], project_id=project_id)

                for f in files:
                    content_hash = file_hash_map[f["path"]]

                    if not force:
                        cached = await get_cached_analysis(db, project_id, content_hash)
                        if cached:
                            result_map[f["path"]] = cached
                            cached_hashes.add(content_hash)

                uncached_files = [
                    f for f in files
                    if file_hash_map[f["path"]] not in cached_hashes
                ]

                if uncached_files:
                    ai_results = await asyncio.gather(
                        *[
                            orchestrator.analyze_file(f["path"], f["content"], f["language"])
                            for f in uncached_files
                        ],
                        return_exceptions=True,
                    )

                    for f_meta, result in zip(uncached_files, ai_results):
                        if isinstance(result, Exception):
                            logger.error(f"Analysis failed for {f_meta['path']}: {result}")
                            f_data = {"file_name": f_meta["path"], "error": str(result)}
                        else:
                            f_data = result
                        result_map[f_meta["path"]] = f_data

                await db.execute(
                    sa_delete(FileAnalysis).where(FileAnalysis.project_id == project_id)
                )

                file_results: list[dict] = []
                for f_meta in files:
                    f_data = result_map.get(f_meta["path"], {"file_name": f_meta["path"], "error": "No result"})
                    file_results.append(f_data)
                    content_hash = file_hash_map[f_meta["path"]]
                    file_analysis = FileAnalysis(
                        project_id=project_id,
                        file_path=f_data.get("file_name", f_meta["path"]),
                        language=f_data.get("language", f_meta["language"]),
                        summary=f_data.get("summary", ""),
                        layer=f_data.get("layer"),
                        functions=f_data.get("functions"),
                        classes=f_data.get("classes"),
                        dependencies=f_data.get("dependencies"),
                        external_integrations=f_data.get("external_integrations"),
                        risks=f_data.get("risks"),
                        raw_llm_response=json.dumps(f_data),
                        content_hash=content_hash,
                    )
                    db.add(file_analysis)

                await db.flush()

                dependency_graph = orchestrator.build_dependency_graph(file_results)
                project.dependency_graph = dependency_graph

                project_metadata = {
                    "languages": project.languages or {},
                    "frameworks": project.frameworks or {},
                    "entry_points": project.entry_points or [],
                    "dependency_summary": project.dependency_summary or {},
                    "file_count": project.file_count,
                }

                architecture = await orchestrator.extract_architecture(
                    file_results, project_metadata, dependency_graph
                )
                project.architecture_summary = architecture

                risks = await orchestrator.assess_risks(architecture, project_metadata)
                project.risk_assessment = risks

                try:
                    from app.services.report_service import ReportGenerationService
                    pdf_markdown = await ReportGenerationService.generate_analysis_report(project_id)
                    project.pdf_report_markdown = pdf_markdown
                    logger.info(f"PDF report auto-generated for project {project_id}")
                except Exception as pdf_err:
                    logger.warning(f"PDF auto-generation failed (non-critical): {pdf_err}")

                metrics = orchestrator.get_metrics()
                logger.info(
                    "analysis_pipeline_complete",
                    extra={
                        "project_id": project_id,
                        "file_count": len(file_results),
                        "cached_count": len(cached_hashes),
                        "uncached_count": len(uncached_files) if uncached_files else 0,
                        "total_agent_time_ms": metrics.get("total_elapsed_ms"),
                        "agent_success_rate": metrics.get("success_rate"),
                        "avg_confidence": metrics.get("avg_confidence"),
                    },
                )

                project.status = ProjectStatus.ANALYZED
                await db.commit()
                logger.info(f"Analysis complete for project {project_id}")

                task = asyncio.create_task(
                    _pregenerate_explanations(project_id, zip_bytes)
                )
                task.add_done_callback(
                    lambda t: _log_task_failure(t, project_id)
                )

            except Exception as e:
                logger.exception(f"Analysis failed for project {project_id}: {e}")
                try:
                    project.status = ProjectStatus.FAILED
                    await db.commit()
                except Exception:
                    pass


def _log_task_failure(task: asyncio.Task, project_id: str) -> None:
    """Callback for fire-and-forget tasks — logs exceptions instead of swallowing them."""
    if task.cancelled():
        return
    exc = task.exception()
    if exc:
        logger.error(
            f"Background task failed for project {project_id}: {exc}",
            exc_info=exc,
        )


async def _pregenerate_explanations(project_id: str, zip_bytes: bytes) -> None:
    """Background task: generate line-by-line explanations for all functions/classes."""
    logger.info(f"[Pregenerate] Starting background explanation generation for {project_id}")
    try:
        orchestrator = AgentOrchestrator()
        ingestion = IngestionService()
        files_map = {f["path"]: f["content"] for f in ingestion.extract_files_for_analysis(zip_bytes)}

        async with background_session_factory() as db:
            result = await db.execute(
                select(FileAnalysis).where(FileAnalysis.project_id == project_id)
            )
            file_analyses = result.scalars().all()

            for fa in file_analyses:
                file_content = files_map.get(fa.file_path, "")
                if not file_content:
                    continue

                funcs = list(fa.functions or [])
                classes = list(fa.classes or [])

                tasks = []
                refs: list[tuple[list, int]] = []

                for i, fn in enumerate(funcs):
                    if fn.get("name") and not fn.get("explanation_blocks"):
                        tasks.append(orchestrator.explain_code_entity(
                            fa.file_path, file_content, "function", fn["name"]
                        ))
                        refs.append((funcs, i))

                for i, cls in enumerate(classes):
                    if cls.get("name") and not cls.get("explanation_blocks"):
                        tasks.append(orchestrator.explain_code_entity(
                            fa.file_path, file_content, "class", cls["name"]
                        ))
                        refs.append((classes, i))

                if not tasks:
                    continue

                exp_results = await asyncio.gather(*tasks, return_exceptions=True)

                changed = False
                for (entity_list, idx), res in zip(refs, exp_results):
                    if isinstance(res, dict) and "error" not in res:
                        entity_list[idx]["full_code_snippet"] = res.get("full_code_snippet")
                        entity_list[idx]["explanation_blocks"] = res.get("explanation_blocks")
                        changed = True

                if changed:
                    from sqlalchemy import update as sa_update
                    await db.execute(
                        sa_update(FileAnalysis)
                        .where(FileAnalysis.id == fa.id)
                        .values(functions=funcs, classes=classes)
                    )
                    await db.commit()
                    logger.info(f"[Pregenerate] Saved explanations for {fa.file_path}")

        logger.info(f"[Pregenerate] Finished background explanation generation for {project_id}")

    except Exception as e:
        logger.warning(f"[Pregenerate] Background explanation generation failed (non-critical): {e}")
