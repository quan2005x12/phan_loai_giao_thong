from typing import Optional

from fastapi import APIRouter, Query, Request

from backend.schemas.models import RulesListResponse

router = APIRouter(prefix="/api/v1/rules", tags=["Rules"])


@router.get("", response_model=RulesListResponse)
def list_apriori_rules(
    request: Request,
    predicted_class: Optional[str] = Query(None, description="Lọc theo lớp dự đoán"),
    search: Optional[str] = Query(None, description="Tìm theo đặc trưng vế trái"),
    min_confidence: Optional[float] = Query(None, ge=0.0, le=1.0),
    sort_by: str = Query("confidence", pattern="^(confidence|support)$"),
):
    rule_service = request.app.state.rule_service
    return rule_service.list_rules(
        predicted_class=predicted_class,
        search=search,
        min_confidence=min_confidence,
        sort_by=sort_by,
    )
