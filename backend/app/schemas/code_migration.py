"""Code migration request/response schemas."""

import json
from typing import Optional, Any
from datetime import datetime
from pydantic import BaseModel, Field, field_validator


class CodeMigrateRequest(BaseModel):
    """Request body to kick off a code migration pipeline."""

    target_language: str = Field(
        ..., description="Target programming language for the migration"
    )
    source_language: Optional[str] = Field(
        None,
        description="Source language (auto-detected from project if omitted)",
    )
    options: Optional[dict] = Field(
        None,
        description="Optional migration hints (e.g. framework preferences)",
    )


class CodeMigrationStatusResponse(BaseModel):
    """Lightweight status view — no heavy JSONB payloads."""

    id: str
    project_id: str
    source_language: str
    target_language: str
    status: str
    current_step: int
    step_timings: Optional[dict] = None
    error_details: Optional[str] = None
    created_at: datetime

    @field_validator("step_timings", mode="before")
    @classmethod
    def parse_step_timings(cls, v: Any) -> Any:
        if isinstance(v, str):
            try:
                return json.loads(v)
            except Exception:
                return v
        return v

    model_config = {"from_attributes": True}


class CodeMigrationDetailResponse(BaseModel):
    """Full detail view — includes all step outputs."""

    id: str
    project_id: str
    source_language: str
    target_language: str
    status: str
    current_step: int
    source_analysis: Optional[dict] = None
    migrated_files: Optional[list] = None
    validation_report: Optional[dict] = None
    test_report: Optional[dict] = None
    package_manifest: Optional[dict] = None
    final_output_url: Optional[str] = None
    step_timings: Optional[dict] = None
    error_details: Optional[str] = None
    created_at: datetime

    @field_validator(
        "source_analysis", "migrated_files", "validation_report",
        "test_report", "package_manifest", "step_timings",
        mode="before",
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
