"""Code Understanding Agent — deep structural/semantic analysis for migration.

Analyses source code structure, type systems, error handling, concurrency,
dependencies, and language-specific idioms to prepare for cross-language migration.
"""

from __future__ import annotations

import json

from agents import Agent

from app.agents.base import create_agent
from app.ai.prompts import CODE_UNDERSTANDING_SYSTEM, CODE_UNDERSTANDING_USER
from app.utils.safe_format import safe_prompt_format

INSTRUCTIONS = CODE_UNDERSTANDING_SYSTEM


def create_code_understanding_agent() -> Agent:
    """Create the Code Understanding agent."""
    return create_agent(
        name="Code Understanding",
        instructions=INSTRUCTIONS,
        temperature=0.1,
        max_tokens=8192,
    )


def format_code_understanding_input(
    files: list[dict],
    source_language: str,
    target_language: str,
) -> str:
    """Format the user message for code understanding — uses the original prompt template.

    For multi-file input the files are concatenated into a single prompt so the
    agent can reason about cross-file relationships.
    """
    code_sections: list[str] = []
    file_paths: list[str] = []
    for f in files:
        fp = f.get("file_path", f.get("path", "unknown"))
        file_paths.append(fp)
        code_sections.append(
            f"// === {fp} ===\n{f.get('content', f.get('code', ''))}"
        )

    combined_code = "\n\n".join(code_sections)
    combined_path = ", ".join(file_paths)

    return safe_prompt_format(
        CODE_UNDERSTANDING_USER,
        source_language=source_language,
        target_language=target_language,
        file_path=combined_path,
        source_language_lower=source_language.lower().split()[0],
        code=combined_code,
    )
