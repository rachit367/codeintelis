"""Report Generation Service — uses agent-based LLM calls to produce structured PDF-ready markdown reports.

Refactored to use the Agent-based orchestrator (OpenAI Agents SDK).
"""

import json
import logging

from app.agents.orchestrator import AgentOrchestrator
from app.db.session import background_session_factory
from app.models.project import Project
from app.models.file_analysis import FileAnalysis
from app.models.migration_report import MigrationReport
from sqlalchemy import select

logger = logging.getLogger("codeintelis.services")


class ReportGenerationService:
    """Generates comprehensive markdown reports via AI agents."""

    @staticmethod
    async def generate_analysis_report(project_id: str) -> str:
        """Generate a detailed analysis report in Markdown via the Report Generator agent."""
        async with background_session_factory() as db:
            result = await db.execute(
                select(Project).where(Project.id == project_id)
            )
            project = result.scalar_one_or_none()
            if not project:
                raise ValueError(f"Project {project_id} not found")

            result = await db.execute(
                select(FileAnalysis).where(FileAnalysis.project_id == project_id)
            )
            file_analyses = result.scalars().all()

            fa_summary_lines = []
            for fa in file_analyses[:80]:
                fa_summary_lines.append(
                    f"- **{fa.file_path}** [{fa.language}] (layer: {fa.layer or 'unknown'}): {fa.summary or 'N/A'}"
                )
            file_analyses_summary = "\n".join(fa_summary_lines) or "No file analyses available."

            orchestrator = AgentOrchestrator()
            logger.info(f"Generating PDF analysis report for project {project_id}")

            return await orchestrator.generate_analysis_report_markdown(
                project_name=project.name,
                file_count=project.file_count or 0,
                languages=project.languages or {},
                frameworks=project.frameworks or {},
                entry_points=project.entry_points or [],
                architecture_summary=project.architecture_summary or {},
                risk_assessment=project.risk_assessment or [],
                file_analyses_summary=file_analyses_summary,
                dependency_graph=project.dependency_graph or {},
            )

    @staticmethod
    async def generate_migration_report(project_id: str) -> str:
        """Generate a detailed migration report in Markdown via the Report Generator agent."""
        async with background_session_factory() as db:
            result = await db.execute(
                select(Project).where(Project.id == project_id)
            )
            project = result.scalar_one_or_none()
            if not project:
                raise ValueError(f"Project {project_id} not found")

            result = await db.execute(
                select(MigrationReport)
                .where(MigrationReport.project_id == project_id)
                .order_by(MigrationReport.created_at.desc())
            )
            migration = result.scalar_one_or_none()
            if not migration:
                raise ValueError(f"No migration report found for project {project_id}")

            orchestrator = AgentOrchestrator()
            logger.info(f"Generating PDF migration report for project {project_id}")

            return await orchestrator.generate_migration_report_markdown(
                project_name=project.name,
                strategy_type=str(migration.strategy_type or "lift_shift"),
                architecture_summary=project.architecture_summary or {},
                migration_data=migration.report_data or {},
                risk_assessment=migration.risks or project.risk_assessment or [],
                timeline_data=migration.timeline or {},
            )
