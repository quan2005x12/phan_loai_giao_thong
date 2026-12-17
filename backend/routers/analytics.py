from fastapi import APIRouter, Request

router = APIRouter(prefix="/api/v1/analytics", tags=["Analytics"])


@router.get("")
def get_model_analytics(request: Request):
    rule_service = request.app.state.rule_service
    return rule_service.get_analytics()
