"""Project request/response schemas."""

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field


class ProjectCreateResponse(BaseModel):
    id: str
    name: str
    status: str
    blob_url: Optional[str] = None
    created_at: datetime

    model_config = {"from_attributes": True}


class ProjectDetailResponse(BaseModel):
    id: str
    name: str
    status: str
    blob_url: Optional[str] = None
    file_count: int = 0
    total_size_bytes: int = 0
    languages: Optional[dict] = None
    frameworks: Optional[dict] = None
    entry_points: Optional[list] = None
    dependency_summary: Optional[dict] = None
    file_tree: Optional[dict] = None
    architecture_summary: Optional[dict] = None
    dependency_graph: Optional[dict] = None
    risk_assessment: Optional[list] = None
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class ProjectListResponse(BaseModel):
    projects: list[ProjectCreateResponse]
    total: int
