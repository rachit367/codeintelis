"""Report Generator Agent — produces PDF-ready markdown reports.

Uses the exact same prompt templates as the legacy system for output compatibility.
Reports return raw markdown (not structured JSON), so output_type is not used.
"""

from __future__ import annotations

import json

from agents import Agent

from app.agents.base import create_agent
from app.ai.prompts import (
    PDF_REPORT_SYSTEM,
    PDF_ANALYSIS_REPORT_USER,
    PDF_MIGRATION_REPORT_USER,
)
from app.utils.safe_format import safe_prompt_format

INSTRUCTIONS = PDF_REPORT_SYSTEM


def create_report_generator() -> Agent:
    """Create the Report Generator agent. No output_type — returns raw markdown."""
    return create_agent(
        name="Report Generator",
        instructions=INSTRUCTIONS,
        max_tokens=8192,
        temperature=0.4,
    )


def format_analysis_report_input(
    project_name: str,
    file_count: int,
    languages: dict,
    frameworks: dict,
    entry_points: list,
    architecture_summary: dict,
    risk_assessment: list,
    file_analyses_summary: str,
    dependency_graph: dict,
) -> str:
    """Format using the original prompt template."""
    return safe_prompt_format(
        PDF_ANALYSIS_REPORT_USER,
        project_name=project_name,
        file_count=str(file_count),
        languages=json.dumps(languages, indent=2),
        frameworks=json.dumps(frameworks, indent=2),
        entry_points=json.dumps(entry_points, indent=2),
        architecture_summary=json.dumps(architecture_summary, indent=2),
        risk_assessment=json.dumps(risk_assessment, indent=2),
        file_analyses_summary=file_analyses_summary,
        dependency_graph=json.dumps(dependency_graph, indent=2),
    )


def format_migration_report_input(
    project_name: str,
    strategy_type: str,
    architecture_summary: dict,
    migration_data: dict,
    risk_assessment: list,
    timeline_data: dict,
) -> str:
    """Format using the original prompt template."""
    return safe_prompt_format(
        PDF_MIGRATION_REPORT_USER,
        project_name=project_name,
        strategy_type=strategy_type,
        architecture_summary=json.dumps(architecture_summary, indent=2),
        migration_data=json.dumps(migration_data, indent=2),
        risk_assessment=json.dumps(risk_assessment, indent=2),
        timeline_data=json.dumps(timeline_data, indent=2),
    )
