"""Code Migration Agent — converts source code between programming languages.

Translates imports, types, error handling, concurrency patterns, and idioms
while preserving all business logic and producing idiomatic target-language code.
"""

from __future__ import annotations

import json

from agents import Agent

from app.agents.base import create_agent
from app.ai.prompts import CODE_MIGRATION_SYSTEM, CODE_MIGRATION_USER
from app.utils.safe_format import safe_prompt_format

INSTRUCTIONS = CODE_MIGRATION_SYSTEM


def create_code_migration_agent() -> Agent:
    """Create the Code Migration agent."""
    return create_agent(
        name="Code Migration",
        instructions=INSTRUCTIONS,
        temperature=0.1,
        max_tokens=8192,
    )


def format_code_migration_input(
    source_analysis: dict,
    files: list[dict],
    source_language: str,
    target_language: str,
) -> str:
    """Format the user message for code migration — uses the original prompt template.

    Combines source analysis context with the original source code so the
    migration agent can make informed translation decisions.
    """
    code_sections: list[str] = []
    for f in files:
        fp = f.get("file_path", f.get("path", "unknown"))
        code_sections.append(
            f"// === {fp} ===\n{f.get('content', f.get('code', ''))}"
        )
    combined_code = "\n\n".join(code_sections)

    return safe_prompt_format(
        CODE_MIGRATION_USER,
        source_language=source_language,
        target_language=target_language,
        source_analysis=json.dumps(source_analysis, indent=2),
        source_language_lower=source_language.lower().split()[0],
        code=combined_code,
        target_language_version="latest stable",
        target_framework="auto-detect",
        preserve_comments="true",
    )
