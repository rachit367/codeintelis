"""Migration Planner Agents — generates migration plans based on strategy and architecture.

Uses the exact same prompt templates as the legacy system for output compatibility.
All prompts imported from app.ai.prompts to maintain identical JSON structures.
"""

from __future__ import annotations

import json

from agents import Agent

from app.agents.base import create_agent
from app.utils.safe_format import safe_prompt_format
from app.ai.prompts import (
    ARCH_CLASSIFICATION_SYSTEM,
    ARCH_CLASSIFICATION_USER,
    LIFT_SHIFT_SYSTEM,
    LIFT_SHIFT_USER,
    MICROSERVICES_SYSTEM,
    MICROSERVICES_USER,
    BACKEND_MICROSERVICES_SYSTEM,
    BACKEND_MICROSERVICES_USER,
    FRONTEND_MICROFRONTEND_SYSTEM,
    FRONTEND_MICROFRONTEND_USER,
    MVC_SPLIT_SYSTEM,
    MVC_SPLIT_USER,
)



def create_arch_classifier() -> Agent:
    return create_agent(
        name="Architecture Classifier",
        instructions=ARCH_CLASSIFICATION_SYSTEM,
    )


def format_classification_input(architecture_summary: dict, project_metadata: dict) -> str:
    return safe_prompt_format(
        ARCH_CLASSIFICATION_USER,
        architecture_summary=json.dumps(architecture_summary, indent=2),
        languages=json.dumps(project_metadata.get("languages", {})),
        frameworks=json.dumps(project_metadata.get("frameworks", {})),
        file_count=str(project_metadata.get("file_count", 0)),
        entry_points=json.dumps(project_metadata.get("entry_points", [])),
    )



def create_lift_shift_planner() -> Agent:
    return create_agent(
        name="Lift & Shift Planner",
        instructions=LIFT_SHIFT_SYSTEM,
        max_tokens=8192,
    )


def format_lift_shift_input(
    architecture_summary: dict, project_metadata: dict, risks: list[dict]
) -> str:
    return safe_prompt_format(
        LIFT_SHIFT_USER,
        architecture_summary=json.dumps(architecture_summary, indent=2),
        languages=json.dumps(project_metadata.get("languages", {})),
        frameworks=json.dumps(project_metadata.get("frameworks", {})),
        entry_points=json.dumps(project_metadata.get("entry_points", [])),
        dependencies=json.dumps(project_metadata.get("dependency_summary", {})),
        risks=json.dumps(risks, indent=2),
    )



def create_backend_microservices_planner() -> Agent:
    return create_agent(
        name="Backend Microservices Planner",
        instructions=BACKEND_MICROSERVICES_SYSTEM,
        max_tokens=8192,
    )


def format_backend_microservices_input(
    architecture_summary: dict, project_metadata: dict, classification: dict
) -> str:
    return safe_prompt_format(
        BACKEND_MICROSERVICES_USER,
        classification=json.dumps(classification, indent=2),
        architecture_summary=json.dumps(architecture_summary, indent=2),
        languages=json.dumps(project_metadata.get("languages", {})),
        frameworks=json.dumps(project_metadata.get("frameworks", {})),
        dependencies=json.dumps(project_metadata.get("dependency_summary", {})),
    )



def create_frontend_microfrontend_planner() -> Agent:
    return create_agent(
        name="Frontend Micro-Frontend Planner",
        instructions=FRONTEND_MICROFRONTEND_SYSTEM,
        max_tokens=8192,
    )


def format_frontend_microfrontend_input(
    architecture_summary: dict, project_metadata: dict, classification: dict
) -> str:
    return safe_prompt_format(
        FRONTEND_MICROFRONTEND_USER,
        classification=json.dumps(classification, indent=2),
        architecture_summary=json.dumps(architecture_summary, indent=2),
        languages=json.dumps(project_metadata.get("languages", {})),
        frameworks=json.dumps(project_metadata.get("frameworks", {})),
        dependencies=json.dumps(project_metadata.get("dependency_summary", {})),
    )



def create_mvc_split_planner() -> Agent:
    return create_agent(
        name="MVC Split Planner",
        instructions=MVC_SPLIT_SYSTEM,
        max_tokens=8192,
    )


def format_mvc_split_input(
    architecture_summary: dict, project_metadata: dict, classification: dict
) -> str:
    return safe_prompt_format(
        MVC_SPLIT_USER,
        classification=json.dumps(classification, indent=2),
        architecture_summary=json.dumps(architecture_summary, indent=2),
        languages=json.dumps(project_metadata.get("languages", {})),
        frameworks=json.dumps(project_metadata.get("frameworks", {})),
        dependencies=json.dumps(project_metadata.get("dependency_summary", {})),
    )



def create_microservices_planner() -> Agent:
    return create_agent(
        name="Microservices Planner",
        instructions=MICROSERVICES_SYSTEM,
        max_tokens=8192,
    )


def format_microservices_input(
    architecture_summary: dict, project_metadata: dict
) -> str:
    return safe_prompt_format(
        MICROSERVICES_USER,
        architecture_summary=json.dumps(architecture_summary, indent=2),
        modules=json.dumps(architecture_summary.get("modules", []), indent=2),
        languages=json.dumps(project_metadata.get("languages", {})),
        frameworks=json.dumps(project_metadata.get("frameworks", {})),
        dependencies=json.dumps(project_metadata.get("dependency_summary", {})),
        database_interactions=json.dumps(
            architecture_summary.get("database_interactions", []), indent=2
        ),
        api_surface=json.dumps(
            architecture_summary.get("api_surface", []), indent=2
        ),
    )
