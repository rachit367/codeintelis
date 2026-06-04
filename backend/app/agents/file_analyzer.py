"""File Analyzer Agent — per-file source code analysis.

Replaces: app.ai.orchestrator.AIOrchestrator.analyze_file()
Uses the exact same prompt templates as the legacy system for output compatibility.
"""

from __future__ import annotations

from agents import Agent

from app.agents.base import create_agent
from app.ai.prompts import FILE_ANALYSIS_SYSTEM, FILE_ANALYSIS_USER
from app.utils.safe_format import safe_prompt_format

INSTRUCTIONS = FILE_ANALYSIS_SYSTEM


def create_file_analyzer() -> Agent:
    """Create the File Analyzer agent."""
    return create_agent(
        name="File Analyzer",
        instructions=INSTRUCTIONS,
        temperature=0.1,
    )


def format_file_analysis_input(file_path: str, content: str, language: str) -> str:
    """Format the user message for file analysis — uses the original prompt template."""
    return safe_prompt_format(
        FILE_ANALYSIS_USER,
        file_path=file_path,
        language=language,
        language_lower=language.lower().split()[0],
        code=content,
    )
