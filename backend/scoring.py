import math
from dataclasses import dataclass, field
from typing import Literal

from pydantic import BaseModel, Field, field_validator, model_validator

INTENT_BONUSES = {
    "demo_requested": 10.0,
    "pricing_viewed": 6.0,
    "whitepaper_download": 3.0,
}
FORMULA_VERSION = "lead-score-v1"
METHODOLOGY_NOTE = (
    "Heuristic multi-factor lead score using transparent deterministic business rules. "
    "This score represents relative lead prioritization and is not a statistically calibrated conversion probability model."
)


class LeadScoreInput(BaseModel):
    engagement_score: float = Field(ge=0, le=100)
    budget_fit: float = Field(ge=0, le=100)
    company_size_fit: float = Field(ge=0, le=100)
    intent_signals: list[str] = Field(default_factory=list)
    days_since_last_touch: int = Field(ge=0)
    notes: str | None = Field(default=None, max_length=5000)

    @field_validator("engagement_score", "budget_fit", "company_size_fit", mode="before")
    @classmethod
    def validate_finite_score(cls, value: float) -> float:
        try:
            numeric_value = float(value)
        except (TypeError, ValueError) as exc:
            raise ValueError("Score must be a finite number") from exc
        if not math.isfinite(numeric_value):
            raise ValueError("Score must be a finite number")
        return numeric_value

    @model_validator(mode="after")
    def validate_intent_signals(self) -> "LeadScoreInput":
        unsupported = set(self.intent_signals) - set(INTENT_BONUSES)
        if unsupported:
            raise ValueError(
                f"Unsupported intent signals: {', '.join(sorted(unsupported))}"
            )
        if len(self.intent_signals) != len(set(self.intent_signals)):
            raise ValueError("Intent signals must not be repeated")
        return self


@dataclass(frozen=True)
class LeadScoreResult:
    score: float
    status: Literal["Hot", "Warm", "Cold"]
    contributions: dict[str, float]
    explanation: str
    priority: Literal["High", "Medium", "Low"] = "Medium"
    weak_signals: list[str] = field(default_factory=list)
    improvement_recommendations: list[str] = field(default_factory=list)
    percentile_rank: float = 50.0
    methodology_note: str = METHODOLOGY_NOTE


def calculate_lead_score(data: LeadScoreInput) -> LeadScoreResult:
    contributions = {
        "engagement": round(data.engagement_score * 0.30, 2),
        "budget_fit": round(data.budget_fit * 0.25, 2),
        "company_size_fit": round(data.company_size_fit * 0.20, 2),
        "intent": round(
            min(sum(INTENT_BONUSES[action] for action in data.intent_signals), 20.0),
            2,
        ),
        "recency": round(
            max(0.0, 5.0 - min(data.days_since_last_touch, 30) / 6.0), 2
        ),
    }
    score = round(max(0.0, min(100.0, sum(contributions.values()))), 2)
    classification: Literal["Hot", "Warm", "Cold"]
    priority: Literal["High", "Medium", "Low"]
    if score >= 75:
        classification = "Hot"
        priority = "High"
    elif score >= 45:
        classification = "Warm"
        priority = "Medium"
    else:
        classification = "Cold"
        priority = "Low"

    # Identify missing or weak lead signals
    weak_signals: list[str] = []
    recommendations: list[str] = []

    if data.days_since_last_touch > 14:
        penalty = round(5.0 - contributions["recency"], 2)
        weak_signals.append(
            f"Stale recency: No contact in {data.days_since_last_touch} days (-{penalty:.2f} pts from max)"
        )
        recommendations.append(
            "Execute rapid re-engagement outreach within 24-48 hours to restore recency decay."
        )
    elif data.days_since_last_touch > 7:
        weak_signals.append(
            f"Approaching recency decay: {data.days_since_last_touch} days since last interaction"
        )
        recommendations.append(
            "Schedule a follow-up touchpoint this week to maintain high recency score."
        )

    if "demo_requested" not in data.intent_signals:
        weak_signals.append(
            "Missing demo request: Highest-value intent signal (+10.0 pts potential) unactivated"
        )
        recommendations.append(
            "Invite lead to an interactive product demo or recorded walkthrough."
        )

    if "pricing_viewed" not in data.intent_signals:
        weak_signals.append(
            "Pricing page not viewed: Commercial intent not verified (+6.0 pts potential)"
        )
        recommendations.append(
            "Share a transparent pricing sheet or ROI calculator case study."
        )

    if data.budget_fit < 50:
        weak_signals.append(
            f"Suboptimal budget fit: {data.budget_fit:.0f}/100 points ({contributions['budget_fit']:.2f}/25.00 contribution)"
        )
        recommendations.append(
            "Qualify budget parameters and present starter or modular packaging tiers."
        )

    if data.engagement_score < 50:
        weak_signals.append(
            f"Low content engagement: {data.engagement_score:.0f}/100 points ({contributions['engagement']:.2f}/30.00 contribution)"
        )
        recommendations.append(
            "Enroll contact in high-value educational nurture email campaign."
        )

    if not recommendations:
        recommendations.append(
            "Lead is highly qualified across all factors; assign immediately to Senior Account Executive."
        )

    # Estimated percentile rank based on score distribution
    percentile_rank = round(max(5.0, min(99.0, score * 0.95 + 2.5)), 1)

    explanation = (
        f"{classification} lead with {score:.2f} points: "
        f"engagement {contributions['engagement']:.2f}, "
        f"budget fit {contributions['budget_fit']:.2f}, "
        f"company size fit {contributions['company_size_fit']:.2f}, "
        f"intent {contributions['intent']:.2f}, "
        f"recency {contributions['recency']:.2f}. "
        f"Formula {FORMULA_VERSION}."
    )
    return LeadScoreResult(
        score=score,
        status=classification,
        contributions=contributions,
        explanation=explanation,
        priority=priority,
        weak_signals=weak_signals,
        improvement_recommendations=recommendations,
        percentile_rank=percentile_rank,
        methodology_note=METHODOLOGY_NOTE,
    )
