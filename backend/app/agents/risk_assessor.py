"""Risk Assessment Agent — evaluates migration risks from architecture analysis.

Replaces: app.ai.orchestrator.AIOrchestrator.assess_risks()
Uses the exact same prompt templates as the legacy system for output compatibility.
"""

from __future__ import annotations

import json

from agents import Agent

from app.agents.base import create_agent
from app.ai.prompts import RISK_ASSESSMENT_SYSTEM, RISK_ASSESSMENT_USER
from app.utils.safe_format import safe_prompt_format

INSTRUCTIONS = RISK_ASSESSMENT_SYSTEM


def create_risk_assessor() -> Agent:
    """Create the Risk Assessment agent."""
    return create_agent(
        name="Risk Assessor",
        instructions=INSTRUCTIONS,
    )


def format_risk_assessment_input(
    architecture_summary: dict,
    project_metadata: dict,
) -> str:
    """Format the user message for risk assessment — uses original prompt template."""
    coupling = []
    for mod in architecture_summary.get("modules", []):
        coupling.append(f"- {mod.get('name')}: coupling={mod.get('coupling', '?')}")

    return safe_prompt_format(
        RISK_ASSESSMENT_USER,
        architecture_summary=json.dumps(architecture_summary, indent=2),
        languages=json.dumps(project_metadata.get("languages", {})),
        frameworks=json.dumps(project_metadata.get("frameworks", {})),
        coupling_analysis="\n".join(coupling) or "No modules detected",
    )
