"""Code Packaging Agent — generates production-ready project scaffolding.

Creates directory structure, dependency manifests, build configs, CI/CD
pipelines, environment templates, and README documentation for migrated code.
"""

from __future__ import annotations

import json

from agents import Agent

from app.agents.base import create_agent
from app.ai.prompts import CODE_PACKAGING_SYSTEM, CODE_PACKAGING_USER
from app.utils.safe_format import safe_prompt_format

INSTRUCTIONS = CODE_PACKAGING_SYSTEM


def create_code_packaging_agent() -> Agent:
    """Create the Code Packaging agent."""
    return create_agent(
        name="Code Packaging",
        instructions=INSTRUCTIONS,
        temperature=0.1,
        max_tokens=8192,
    )


def format_code_packaging_input(
    migrated_files: list[dict],
    test_report: dict,
    target_language: str,
    project_name: str,
) -> str:
    """Format the user message for project packaging — uses the original prompt template.

    Provides migrated code files, test files from the test report, and
    dependency mappings so the agent can generate complete project scaffolding.
    """
    migrated_summaries: list[str] = []
    for f in migrated_files:
        fp = f.get("file_path", f.get("path", "unknown"))
        migrated_summaries.append(
            f"- {fp}: {f.get('changes_summary', f.get('summary', 'migrated source'))}"
        )
    migrated_files_summary = "\n".join(migrated_summaries)

    generated_tests = test_report.get("generated_tests", {})
    raw_test_files = (
        generated_tests.get("test_files")
        or generated_tests.get("tests")
        or test_report.get("test_files")
        or []
    )
    test_summaries: list[str] = []
    for tf in raw_test_files:
        if isinstance(tf, dict):
            fp = tf.get("file_path", tf.get("path", "unknown"))
            count = tf.get("tests_count", tf.get("test_count", 0))
            test_summaries.append(f"- {fp}: {count} tests")
    test_files_summary = "\n".join(test_summaries) or "No test files generated yet."

    dep_mappings: list[dict] = []
    for mf in migrated_files:
        if isinstance(mf, dict) and mf.get("new_dependencies"):
            dep_mappings.extend(
                mf["new_dependencies"] if isinstance(mf["new_dependencies"], list) else []
            )
    dependency_mappings = json.dumps(dep_mappings, indent=2) if dep_mappings else "[]"

    return safe_prompt_format(
        CODE_PACKAGING_USER,
        target_language=target_language,
        target_framework="auto-detect",
        project_name=project_name,
        migrated_files_summary=migrated_files_summary,
        test_files_summary=test_files_summary,
        dependency_mappings=dependency_mappings,
    )
