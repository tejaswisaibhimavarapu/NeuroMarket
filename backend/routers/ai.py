import json
from typing import Annotated, Any

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse

from .. import db, prompts
from ..llm import generate_structured, require_gemini
from ..rate_limit import rate_limit
from ..schemas import (
    AIRequest,
    CampaignResponse,
    LeadRecommendation,
    LeadScoreRequest,
    LeadScoreResponse,
    MarketAnalysisResponse,
    SalesPitchResponse,
    ScopedAIRequest,
)
from ..scoring import FORMULA_VERSION, calculate_lead_score
from ..security import get_current_user

router = APIRouter()


@router.post(
    "/api/generate-campaign",
    response_model=CampaignResponse,
    dependencies=[Depends(rate_limit("ai"))],
)
def campaign(
    req: ScopedAIRequest, user: Annotated[dict[str, Any], Depends(get_current_user)]
) -> CampaignResponse:
    result = generate_structured(
        prompts.campaign(req.context, db.get_summary(user["id"], **req.model_dump(exclude={"context"}))),
        CampaignResponse,
        require_gemini(),
    )
    db.save_history(user["id"], "generate-campaign", result)
    return result


@router.post(
    "/api/generate-campaign/stream",
    dependencies=[Depends(rate_limit("ai"))],
)
def campaign_stream(
    req: ScopedAIRequest, user: Annotated[dict[str, Any], Depends(get_current_user)]
) -> StreamingResponse:
    client = require_gemini()
    prompt = prompts.campaign(req.context, db.get_summary(user["id"], **req.model_dump(exclude={"context"})))

    def stream_generator():
        yield "event: status\ndata: {\"message\": \"Analyzing context & campaign metrics...\"}\n\n"
        try:
            # We request structured campaign output
            result = generate_structured(prompt, CampaignResponse, client)
            db.save_history(user["id"], "generate-campaign", result)
            yield f"event: data\ndata: {result.model_dump_json()}\n\n"
            yield "event: complete\ndata: {\"done\": true}\n\n"
        except Exception as exc:
            err_payload = json.dumps({"error": str(exc) or "Failed to stream campaign"})
            yield f"event: error\ndata: {err_payload}\n\n"

    return StreamingResponse(stream_generator(), media_type="text/event-stream")


@router.post(
    "/api/sales-pitch",
    response_model=SalesPitchResponse,
    dependencies=[Depends(rate_limit("ai"))],
)
def sales_pitch(
    req: AIRequest, user: Annotated[dict[str, Any], Depends(get_current_user)]
) -> SalesPitchResponse:
    result = generate_structured(
        prompts.sales_pitch(req.context), SalesPitchResponse, require_gemini()
    )
    db.save_history(user["id"], "sales-pitch", result)
    return result


@router.post(
    "/api/lead-score",
    response_model=LeadScoreResponse,
    dependencies=[Depends(rate_limit("ai"))],
)
def lead_scoring(
    req: LeadScoreRequest, user: Annotated[dict[str, Any], Depends(get_current_user)]
) -> LeadScoreResponse:
    scoring_input = req.to_scoring_input()
    calculated = calculate_lead_score(scoring_input)
    next_step = {
        "Hot": "Assign this lead to sales for a personal follow-up within one business day.",
        "Warm": "Follow up this week to confirm needs, budget, and timing.",
        "Cold": "Add this lead to a nurture sequence and rescore after new engagement.",
    }[calculated.status]
    source = "rules"
    if req.use_ai_recommendation:
        try:
            recommendation = generate_structured(
                prompts.lead_recommendation(
                    calculated.score,
                    calculated.status,
                    calculated.contributions,
                    scoring_input.notes,
                ),
                LeadRecommendation,
                require_gemini(),
            )
        except HTTPException as exc:
            if exc.status_code not in {502, 503, 504}:
                raise
        else:
            next_step = recommendation.recommended_next_step
            source = "ai"
    result = LeadScoreResponse(
        score=calculated.score,
        status=calculated.status,
        key_signals=scoring_input.intent_signals,
        recommended_next_step=next_step,
        recommendation_source=source,
        contributions=calculated.contributions,
        formula_version=FORMULA_VERSION,
        explanation=calculated.explanation,
        priority=calculated.priority,
        weak_signals=calculated.weak_signals,
        improvement_recommendations=calculated.improvement_recommendations,
        percentile_rank=calculated.percentile_rank,
        methodology_note=calculated.methodology_note,
    )
    db.save_history(user["id"], "lead-score", result)
    return result


@router.post(
    "/api/market-analysis",
    response_model=MarketAnalysisResponse,
    dependencies=[Depends(rate_limit("ai"))],
)
def market_analysis(
    req: ScopedAIRequest, user: Annotated[dict[str, Any], Depends(get_current_user)]
) -> MarketAnalysisResponse:
    result = generate_structured(
        prompts.market_analysis(req.context, db.get_summary(user["id"], **req.model_dump(exclude={"context"}))),
        MarketAnalysisResponse,
        require_gemini(),
    )
    db.save_history(user["id"], "market-analysis", result)
    return result
