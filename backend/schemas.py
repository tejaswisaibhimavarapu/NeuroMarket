from typing import Literal

from pydantic import BaseModel, Field, model_validator

from .analytics import CampaignFilters, CampaignRecord, CampaignScope
from .scoring import INTENT_BONUSES, LeadScoreInput


class UserAuth(BaseModel):
    username: str = Field(min_length=1, max_length=100)
    password: str = Field(min_length=8, max_length=200)


class AIRequest(BaseModel):
    context: str = Field(min_length=1, max_length=10000)


class ScopedAIRequest(AIRequest, CampaignFilters):
    scope: CampaignScope = "demo"


class CampaignResponse(BaseModel):
    headline: str
    target_audience: str
    channels: list[str]
    messaging_pillars: list[str]
    call_to_action: str


class SalesPitchResponse(BaseModel):
    hook: str
    value_proposition: str
    objection_handlers: list[str]
    closing_line: str


class LeadScoreRequest(BaseModel):
    use_ai_recommendation: bool = False
    context: str | None = Field(default=None, max_length=5000)
    engagement_score: float | None = Field(default=None, ge=0, le=100)
    budget_fit: float | None = Field(default=None, ge=0, le=100)
    company_size_fit: float | None = Field(default=None, ge=0, le=100)
    intent_signals: list[str] | None = None
    days_since_last_touch: int | None = Field(default=None, ge=0)
    notes: str | None = Field(default=None, max_length=5000)

    @model_validator(mode="after")
    def require_structured_input(self) -> "LeadScoreRequest":
        fields = (
            self.engagement_score,
            self.budget_fit,
            self.company_size_fit,
            self.days_since_last_touch,
        )
        if any(value is None for value in fields):
            raise ValueError(
                "Structured lead fields are required; context-only scoring is unsupported"
            )
        signals = self.intent_signals or []
        unsupported = sorted(set(signals) - set(INTENT_BONUSES))
        if unsupported:
            raise ValueError(f"Unsupported intent signals: {', '.join(unsupported)}")
        if len(signals) != len(set(signals)):
            raise ValueError("Intent signals must not be repeated")
        self.intent_signals = signals
        return self

    def to_scoring_input(self) -> LeadScoreInput:
        return LeadScoreInput(
            engagement_score=self.engagement_score,
            budget_fit=self.budget_fit,
            company_size_fit=self.company_size_fit,
            intent_signals=self.intent_signals,
            days_since_last_touch=self.days_since_last_touch,
            notes=self.notes or self.context,
        )


class LeadRecommendation(BaseModel):
    recommended_next_step: str = Field(min_length=1, max_length=2000)


class LeadScoreResponse(BaseModel):
    score: float = Field(ge=0, le=100)
    status: Literal["Hot", "Warm", "Cold"]
    key_signals: list[str]
    recommended_next_step: str
    recommendation_source: Literal["rules", "ai"]
    contributions: dict[str, float]
    formula_version: str
    explanation: str
    priority: Literal["High", "Medium", "Low"] = "Medium"
    weak_signals: list[str] = Field(default_factory=list)
    improvement_recommendations: list[str] = Field(default_factory=list)
    percentile_rank: float = 50.0
    methodology_note: str = ""


class MarketAnalysisResponse(BaseModel):
    strengths: list[str]
    weaknesses: list[str]
    opportunities: list[str]
    threats: list[str]
    strategic_summary: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    username: str


class CampaignImportResponse(BaseModel):
    imported_count: int
    campaigns: list[CampaignRecord]


# Knowledge Base & RAG Schemas
class DocumentRecord(BaseModel):
    id: int
    filename: str
    file_type: str
    file_size: int
    chunk_count: int
    created_at: str
    embedding_backend: str


class DocumentUploadResponse(BaseModel):
    id: int
    filename: str
    file_size: int
    chunk_count: int
    message: str


class RagCitation(BaseModel):
    document_name: str
    chunk_index: int
    snippet: str
    relevance_score: float = 1.0


class RagQueryRequest(BaseModel):
    query: str = Field(min_length=3, max_length=2000)
    top_k: int = Field(default=4, ge=1, le=10)


class RagQueryResponse(BaseModel):
    query: str
    answer: str
    citations: list[RagCitation]
    grounded: bool
    sources_count: int
    answer_source: Literal["gemini", "retrieval"]
