import io
from pathlib import Path

from fastapi import APIRouter, File, Form, HTTPException, Request, UploadFile, status
from PIL import Image, UnidentifiedImageError

from backend.schemas.models import PredictionResponse
from ml.config import DEFAULT_MIN_CLIP_CONF

router = APIRouter(prefix="/api/v1/predictions", tags=["Predictions"])

MAX_UPLOAD_BYTES = 15 * 1024 * 1024  # 15 MB
ALLOWED_EXTENSIONS = {".jpg", ".jpeg", ".png", ".bmp", ".webp"}


@router.post("/image", response_model=PredictionResponse)
def predict_traffic_image(
    request: Request,
    file: UploadFile = File(...),
    mode: str = Form("auto"),
    method: str = Form("best_rule"),
    min_clip_conf: float = Form(DEFAULT_MIN_CLIP_CONF),
    save_history: bool = Form(True),
):
    """
    Classify vehicles in an uploaded traffic image using YOLOv8s + CLIP + Apriori CARs.
    Sync def endpoint so FastAPI runs CPU-bound inference in its threadpool.
    """
    if mode not in ("auto", "street", "crop"):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="mode phải là 'auto', 'street', hoặc 'crop'.",
        )
    if method not in ("best_rule", "weighted"):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="method phải là 'best_rule' hoặc 'weighted'.",
        )
    if not (0.1 <= min_clip_conf <= 0.95):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="min_clip_conf phải nằm trong khoảng [0.10, 0.95].",
        )

    safe_name = Path(file.filename or "upload.jpg").name
    ext = Path(safe_name).suffix.lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Định dạng ảnh không hỗ trợ ({ext}). Chỉ chấp nhận: {', '.join(sorted(ALLOWED_EXTENSIONS))}",
        )

    raw_bytes = file.file.read(MAX_UPLOAD_BYTES + 1)
    if len(raw_bytes) > MAX_UPLOAD_BYTES:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail="Kích thước ảnh vượt quá giới hạn 15MB.",
        )

    try:
        pil_img = Image.open(io.BytesIO(raw_bytes))
        pil_img.load()
    except UnidentifiedImageError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Tệp tải lên không phải là ảnh hợp lệ.",
        ) from exc

    rule_service = request.app.state.rule_service
    if not rule_service.is_ready:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Chưa có tập luật Apriori (artifacts/car_rules.json). Vui lòng chạy huấn luyện trước.",
        )

    inference_service = request.app.state.inference_service
    history_service = request.app.state.history_service

    result, thumb_b64 = inference_service.predict_image(
        image=pil_img,
        filename=safe_name,
        mode=mode,
        method=method,
        min_clip_conf=min_clip_conf,
    )

    if save_history:
        history_id = history_service.save_record(
            filename=safe_name,
            mode_used=result["mode_used"],
            method=result["method"],
            min_clip_conf=result["min_clip_conf"],
            processing_time_ms=result["processing_time_ms"],
            total_vehicles=result["total_vehicles"],
            valid_vehicles=result["valid_vehicles"],
            uncertain_vehicles=result["uncertain_vehicles"],
            class_counts=result["class_counts"],
            thumbnail_base64=thumb_b64,
            full_result=result,
        )
        result["history_id"] = history_id

    return result
