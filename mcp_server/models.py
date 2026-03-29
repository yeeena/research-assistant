from pydantic import BaseModel, field_validator, ConfigDict, model_validator
from typing import Optional


# ============================================================================
# Paper & Storage Models
# ============================================================================

class Paper(BaseModel):
    """MCP-MODELS-001: Paper metadata"""
    id: str
    title: str
    authors: list[str]
    year: Optional[int] = None
    doi: Optional[str] = None
    abstract: Optional[str] = None
    source: str
    url: Optional[str] = None
    pdf_url: Optional[str] = None
    is_open_access: Optional[bool] = None

    model_config = ConfigDict(extra="ignore")


class StoredPaper(BaseModel):
    id: str
    paper_id: Optional[str] = None
    filename: str
    file_path: str
    size: int
    saved_at: str


# ============================================================================
# Request Models
# ============================================================================

class SearchPapersRequest(BaseModel):
    query: str
    limit: int = 10
    year_from: Optional[int] = None
    year_to: Optional[int] = None
    sources: list[str] = ["arxiv", "crossref", "semantic_scholar"]
    sort: str = "relevance"

    model_config = ConfigDict(extra="ignore")

    @field_validator("limit")
    @classmethod
    def validate_limit(cls, v):
        if not 1 <= v <= 100:
            raise ValueError("limit must be between 1 and 100")
        return v


class GetPaperDetailsRequest(BaseModel):
    """MCP-MODELS-002: Paper details request with cross-field validation"""

    paper_id: Optional[str] = None
    doi: Optional[str] = None

    model_config = ConfigDict(extra="ignore")

    @model_validator(mode="after")
    def at_least_one_provided(self):
        """MCP-MODELS-003: Validate at least one identifier provided"""
        if not self.paper_id and not self.doi:
            raise ValueError("MCP-MODELS-003: Either paper_id or doi must be provided")
        return self


class FetchPdfRequest(BaseModel):
    paper_id: Optional[str] = None
    doi: Optional[str] = None
    pdf_url: Optional[str] = None

    model_config = ConfigDict(extra="ignore")


class ExtractTextRequest(BaseModel):
    file_path: str
    max_chars: int = 30000

    model_config = ConfigDict(extra="ignore")

    @field_validator("max_chars")
    @classmethod
    def validate_max_chars(cls, v):
        if v < 100:
            raise ValueError("max_chars must be at least 100")
        return v


class AnalyzePaperRequest(BaseModel):
    text: str
    question: str

    model_config = ConfigDict(extra="ignore")

    @field_validator("text", "question")
    @classmethod
    def validate_not_empty(cls, v):
        if not v or not v.strip():
            raise ValueError("Field cannot be empty")
        return v.strip()


# ============================================================================
# Response Models
# ============================================================================

class SearchPapersResponse(BaseModel):
    papers: list[Paper]
    total: int


class FetchPdfResponse(BaseModel):
    success: bool
    file_path: Optional[str] = None
    filename: Optional[str] = None
    size: Optional[int] = None
    content_type: Optional[str] = None
    reason: Optional[str] = None


class ExtractTextResponse(BaseModel):
    text: str
    truncated: bool
    char_count: int
    page_count: int


class AnalyzePaperResponse(BaseModel):
    answer: str


class StoredPapersResponse(BaseModel):
    papers: list[StoredPaper]


class ErrorResponse(BaseModel):
    error: str
    detail: Optional[str] = None
