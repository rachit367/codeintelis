"""Code Validation Agent — validates migrated code against the original source.

Checks functional completeness, logical correctness, type safety, error
handling fidelity, idiomatic quality, and performance parity.
"""

from __future__ import annotations

import json

from agents import Agent

from app.agents.base import create_agent
from app.ai.prompts import CODE_VALIDATION_SYSTEM, CODE_VALIDATION_USER
from app.utils.safe_format import safe_prompt_format

INSTRUCTIONS = CODE_VALIDATION_SYSTEM


def create_code_validation_agent() -> Agent:
    """Create the Code Validation agent."""
    return create_agent(
        name="Code Validation",
        instructions=INSTRUCTIONS,
        temperature=0.1,
        max_tokens=8192,
    )


def format_code_validation_input(
    source_files: list[dict],
    migrated_files: list[dict],
    source_analysis: dict,
) -> str:
    """Format the user message for code validation — uses the original prompt template.

    Provides both the original and migrated code so the agent can compare them
    side-by-side along with the earlier source analysis for context.
    """
    original_sections: list[str] = []
    for f in source_files:
        fp = f.get("file_path", f.get("path", "unknown"))
        original_sections.append(
            f"// === {fp} ===\n{f.get('content', f.get('code', ''))}"
        )
    original_code = "\n\n".join(original_sections)

    migrated_sections: list[str] = []
    for f in migrated_files:
        fp = f.get("file_path", f.get("path", "unknown"))
        migrated_sections.append(
            f"// === {fp} ===\n{f.get('content', f.get('code', ''))}"
        )
    migrated_code = "\n\n".join(migrated_sections)

    source_language = source_analysis.get("source_language", "Unknown")
    target_language = source_analysis.get("target_language", "Unknown")

    return safe_prompt_format(
        CODE_VALIDATION_USER,
        source_language=source_language,
        source_language_lower=source_language.lower().split()[0],
        original_code=original_code,
        target_language=target_language,
        target_language_lower=target_language.lower().split()[0],
        migrated_code=migrated_code,
        source_analysis=json.dumps(source_analysis, indent=2),
    )
