from typing import Annotated, Any

from fastapi import APIRouter, Depends, Query

from ..analytics import CampaignFilters
from ..db import get_summary
from ..security import get_current_user

router = APIRouter()


@router.get("/api/analytics/summary")
def analytics_summary(
    user: Annotated[dict[str, Any], Depends(get_current_user)],
    filters: Annotated[CampaignFilters, Query()],
) -> dict[str, Any]:
    return get_summary(user["id"], **filters.model_dump())
