from typing import Literal

from pydantic import BaseModel, Field


ResearchMode = Literal["assignment", "executive", "academic", "brief"]
AgentStatus = Literal["queued", "running", "complete", "needs_review", "error"]


class HealthResponse(BaseModel):
    status: str
    service: str


class ResearchRunRequest(BaseModel):
    query: str = Field(min_length=5, max_length=2000)
    mode: ResearchMode = "assignment"


class AskRequest(ResearchRunRequest):
    pass



class SourceEvidence(BaseModel):
    source: str
    source_type: str
    relevance: int = Field(ge=0, le=100)
    confidence: int = Field(ge=0, le=100)
    excerpt: str
    document_id: int | None = None
    page: int = 1
    score: float = 0.0


class AgentEvent(BaseModel):
    node: str
    title: str
    status: AgentStatus
    detail: str
    score: str | None = None


class VerificationDetail(BaseModel):
    status: str
    notes: str
    claims_verified: int
    citations_checked: int


class ReportDetail(BaseModel):
    markdown_path: str | None = None
    pdf_path: str | None = None
    markdown_url: str | None = None
    pdf_url: str | None = None
    status: str


class RunAnalytics(BaseModel):
    execution_time_ms: float
    retrieval_latency_ms: float
    citation_coverage_pct: float
    sources_count: int
    confidence_score: float


class AskResponse(BaseModel):
    run_id: str
    query: str
    answer: str
    confidence: int = Field(ge=0, le=100)
    workflow: list[AgentEvent]
    sources: list[SourceEvidence]
    retrieved_documents: list[SourceEvidence]
    agent_trace: list[AgentEvent]
    analytics: RunAnalytics
    report: ReportDetail
    verification: VerificationDetail
    status: str


class ResearchRunResponse(AskResponse):
    mode: ResearchMode = "assignment"



class DocumentRecord(BaseModel):
    id: int
    filename: str
    source_type: str
    status: str
    chunk_count: int
    error: str | None = None
    created_at: str


class UploadResponse(BaseModel):
    id: int
    filename: str
    source_type: str
    status: str
    chunk_count: int


class AuthRequest(BaseModel):
    name: str | None = None
    email: str
    password: str = Field(min_length=4)


class AuthResponse(BaseModel):
    status: str
    user: dict


class AnalyticsResponse(BaseModel):
    total_runs: int
    total_documents: int
    average_confidence: int
    average_retrieved: int
    source_distribution: list[dict]
    recent_runs: list[dict]


class ReportRecord(BaseModel):
    run_id: str
    query: str
    confidence: int
    status: str
    report_ready: bool
    created_at: str
