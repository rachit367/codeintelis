"""Code Test Generation Agent — generates comprehensive unit tests for migrated code.

Produces tests covering happy-path, edge-case, boundary-value, and error-path
scenarios using the idiomatic testing framework for the target language.
"""

from __future__ import annotations

import json

from agents import Agent

from app.agents.base import create_agent
from app.ai.prompts import CODE_TEST_GENERATION_SYSTEM, CODE_TEST_GENERATION_USER
from app.utils.safe_format import safe_prompt_format

_DEFAULT_FRAMEWORKS: dict[str, str] = {
    "python": "pytest",
    "typescript": "jest",
    "javascript": "jest",
    "java": "junit5",
    "kotlin": "junit5",
    "go": "go test",
    "rust": "cargo test",
    "csharp": "xunit",
    "c#": "xunit",
    "ruby": "rspec",
    "swift": "xctest",
    "php": "phpunit",
}

INSTRUCTIONS = CODE_TEST_GENERATION_SYSTEM


def create_code_test_agent() -> Agent:
    """Create the Code Test Generation agent."""
    return create_agent(
        name="Code Test Generation",
        instructions=INSTRUCTIONS,
        temperature=0.1,
        max_tokens=8192,
    )


def format_code_test_input(
    migrated_files: list[dict],
    validation_report: dict,
    target_language: str,
) -> str:
    """Format the user message for test generation — uses the original prompt template.

    Provides the migrated code and validation report so the agent can focus
    test coverage on areas flagged during validation.
    """
    code_sections: list[str] = []
    for f in migrated_files:
        fp = f.get("file_path", f.get("path", "unknown"))
        code_sections.append(
            f"// === {fp} ===\n{f.get('content', f.get('code', ''))}"
        )
    migrated_code = "\n\n".join(code_sections)

    test_framework = _DEFAULT_FRAMEWORKS.get(
        target_language.lower().split()[0], f"{target_language} standard"
    )

    return safe_prompt_format(
        CODE_TEST_GENERATION_USER,
        target_language=target_language,
        test_framework=test_framework,
        target_language_lower=target_language.lower().split()[0],
        migrated_code=migrated_code,
        validation_report=json.dumps(validation_report, indent=2),
    )
