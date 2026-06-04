"""Code Explanation Agent — generates line-by-line explanations of functions/classes.

Replaces: app.ai.orchestrator.AIOrchestrator.explain_code_entity()
Uses the exact same prompt templates as the legacy system for output compatibility.
"""

from __future__ import annotations

from agents import Agent

from app.agents.base import create_agent
from app.ai.prompts import CODE_EXPLANATION_SYSTEM, CODE_EXPLANATION_USER
from app.utils.safe_format import safe_prompt_format

INSTRUCTIONS = CODE_EXPLANATION_SYSTEM


def create_code_explainer() -> Agent:
    """Create the Code Explanation agent."""
    return create_agent(
        name="Code Explainer",
        instructions=INSTRUCTIONS,
        temperature=0.2,
    )


def format_code_explanation_input(
    file_path: str,
    code: str,
    entity_type: str,
    entity_name: str,
) -> str:
    """Format the user message for code explanation — uses original prompt template."""
    return safe_prompt_format(
        CODE_EXPLANATION_USER,
        file_path=file_path,
        code=code,
        entity_type=entity_type,
        entity_name=entity_name,
    )
