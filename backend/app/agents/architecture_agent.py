"""Architecture Extraction Agent — identifies patterns, layers, modules from file analyses.

Replaces: app.ai.orchestrator.AIOrchestrator.extract_architecture()
Uses the exact same prompt templates as the legacy system for output compatibility.
"""

from __future__ import annotations

import json

from agents import Agent

from app.agents.base import create_agent
from app.ai.prompts import ARCHITECTURE_SYSTEM, ARCHITECTURE_USER
from app.utils.safe_format import safe_prompt_format

INSTRUCTIONS = ARCHITECTURE_SYSTEM


def create_architecture_agent() -> Agent:
    """Create the Architecture Extraction agent."""
    return create_agent(
        name="Architecture Extractor",
        instructions=INSTRUCTIONS,
        max_tokens=8192,
    )


def format_architecture_input(
    file_analyses: list[dict],
    project_metadata: dict,
    dependency_graph: dict,
) -> str:
    """Format the user message for architecture extraction — uses original prompt template."""
    summary_lines = []
    for fa in file_analyses[:100]:
        summary_lines.append(
            f"- {fa.get('file_name', 'unknown')}: {fa.get('summary', 'N/A')} "
            f"[layer={fa.get('layer', '?')}]"
        )
    file_analyses_summary = "\n".join(summary_lines)

    languages = project_metadata.get("languages", {})
    primary_language = max(languages, key=languages.get) if languages else "Unknown"
    frameworks_str = ", ".join(
        project_metadata.get("frameworks", {}).get("detected", [])
    ) or "None detected"

    return safe_prompt_format(
        ARCHITECTURE_USER,
        primary_language=primary_language,
        frameworks=frameworks_str,
        file_count=str(project_metadata.get("file_count", 0)),
        languages=json.dumps(languages),
        entry_points=json.dumps(project_metadata.get("entry_points", [])),
        file_analyses_summary=file_analyses_summary,
        dependency_graph=json.dumps(dependency_graph),
    )
