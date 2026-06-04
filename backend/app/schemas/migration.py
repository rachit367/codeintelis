"""Migration request/response schemas."""

import json
from typing import Optional, Any
from datetime import datetime
from pydantic import BaseModel, Field, field_validator


class MigrateRequest(BaseModel):
    strategy: str = Field(
        ..., pattern="^(lift_shift|microservices)$",
        description="Migration strategy: 'lift_shift' or 'microservices'"
    )


class ServiceDecomposition(BaseModel):
    service_name: str
    responsibility: Optional[str] = ""
    bounded_context: Optional[str] = None
    source_files: Optional[list[str]] = []
    tech_stack: Optional[dict] = {}
    apis: list[dict] = []
    database: Optional[dict] = {}
    communication: Optional[dict] = {}
    dependencies: list[str] = []
    migration_order: int = 0
    strangler_fig_strategy: Optional[str] = None
    refactoring_required: Optional[list[str]] = []
    tight_coupling_issues: Optional[list[str]] = []
    data_flow_diagram: Optional[str] = None
    benefits: Optional[list[str]] = []
    risks: Optional[list[str | dict]] = []
    implementation_steps: Optional[list[str]] = []

    model_config = {"extra": "allow"}


class MigrationReportResponse(BaseModel):
    id: str
    project_id: str
    project_name: Optional[str] = None
    strategy_type: str
    status: str
    report_data: Optional[dict] = None
    architecture_diagram: Optional[str] = None
    deployment_plan: Optional[list | dict] = None
    cost_estimate: Optional[dict] = None
    service_decomposition: Optional[list[dict]] = None
    migration_phases: Optional[list[dict]] = None
    risks: Optional[list[str] | list[dict]] = None
    timeline: Optional[dict] = None
    ci_cd_plan: Optional[dict | list | str] = None
    monitoring_plan: Optional[dict | list | str] = None
    security_plan: Optional[dict | list | str] = None
    pdf_report_markdown: Optional[str] = None
    created_at: datetime

    @field_validator(
        "report_data", "deployment_plan", "cost_estimate", "service_decomposition",
        "migration_phases", "risks", "timeline", "ci_cd_plan", "monitoring_plan", "security_plan",
        mode="before"
    )
    @classmethod
    def parse_json(cls, v: Any) -> Any:
        if isinstance(v, str):
            try:
                return json.loads(v)
            except Exception:
                return v
        return v

    model_config = {"from_attributes": True}
