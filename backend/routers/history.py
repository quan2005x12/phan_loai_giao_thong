from fastapi import APIRouter, HTTPException, Query, Request, status

from backend.schemas.models import HistoryListResponse, PredictionResponse

router = APIRouter(prefix="/api/v1/history", tags=["History"])


@router.get("", response_model=HistoryListResponse)
def list_prediction_history(
    request: Request,
    limit: int = Query(30, ge=1, le=200),
):
    history_service = request.app.state.history_service
    return history_service.list_records(limit=limit)


@router.get("/{record_id}", response_model=PredictionResponse)
def get_prediction_history_detail(request: Request, record_id: int):
    history_service = request.app.state.history_service
    record = history_service.get_record_detail(record_id)
    if record is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Không tìm thấy lịch sử phân loại #{record_id}.",
        )
    return record


@router.delete("/{record_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_prediction_history(request: Request, record_id: int):
    history_service = request.app.state.history_service
    deleted = history_service.delete_record(record_id)
    if not deleted:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Không tìm thấy lịch sử phân loại #{record_id}.",
        )
    return None
