"""Analysis request/response schemas."""

from typing import Optional
from pydantic import BaseModel


class FunctionInfo(BaseModel):
    name: str
    purpose: str = ""
    inputs: list[str] = []
    outputs: list[str] = []
    complexity: str = "low"


class ClassInfo(BaseModel):
    name: str
    purpose: str = ""
    methods: list[str] = []
    attributes: list[str] = []
    parent_classes: list[str] = []


class FileDependencies(BaseModel):
    internal: list[str] = []
    external: list[str] = []


class FileAnalysisResponse(BaseModel):
    id: str
    file_path: str
    language: Optional[str] = None
    summary: Optional[str] = None
    layer: Optional[str] = None
    functions: Optional[list[FunctionInfo]] = None
    classes: Optional[list[ClassInfo]] = None
    dependencies: Optional[FileDependencies] = None
    external_integrations: Optional[list[str]] = None
    risks: Optional[list[str]] = None

    model_config = {"from_attributes": True}


class AnalysisReportResponse(BaseModel):
    project_id: str
    project_name: str
    status: str
    file_count: int
    languages: Optional[dict] = None
    frameworks: Optional[dict] = None
    entry_points: Optional[list] = None
    architecture_summary: Optional[dict] = None
    dependency_graph: Optional[dict] = None
    risk_assessment: Optional[list] = None
    file_analyses: list[FileAnalysisResponse] = []


class DependencyGraphResponse(BaseModel):
    nodes: list[dict]
    edges: list[dict]


class AnalyzeRequest(BaseModel):
    """Trigger analysis — no body required, but can pass options."""
    force_reanalyze: bool = False


class ExplainEntityRequest(BaseModel):
    file_path: str
    entity_type: str
    entity_name: str


class CodeExplanationBlock(BaseModel):
    lines: str
    code: str
    explanation: str


class ExplainEntityResponse(BaseModel):
    entity_name: str
    full_code_snippet: str
    explanation_blocks: list[CodeExplanationBlock]
