from typing import Dict, List, Optional
from pydantic import BaseModel, Field


class RuleItem(BaseModel):
    id: int
    antecedents: List[str]
    predicted_class: str
    predicted_label_vi: str
    support: float
    confidence: float
    lift: float


class DetectedVehicle(BaseModel):
    index: int
    bbox: List[int] = Field(..., description="[x1, y1, x2, y2]")
    crop_image_base64: str
    predicted_class: str
    predicted_label_vi: str
    color: str
    is_uncertain: bool
    max_clip_prob: float
    clip_type_probs: Dict[str, float]
    clip_struct_probs: Dict[str, float]
    transaction_items: List[str]
    matched_rules: List[RuleItem]
    total_matched_rules: int
    rf_reference_class: Optional[str] = None
    rf_reference_label_vi: Optional[str] = None


class PredictionResponse(BaseModel):
    history_id: Optional[int] = None
    filename: str
    mode_used: str
    method: str
    min_clip_conf: float
    processing_time_ms: float
    image_width: int
    image_height: int
    annotated_image_base64: str
    total_vehicles: int
    valid_vehicles: int
    uncertain_vehicles: int
    class_counts: Dict[str, int]
    vehicles: List[DetectedVehicle]


class RulesListResponse(BaseModel):
    generated_at: Optional[str] = None
    default_class: str
    total_rules: int
    filtered_count: int
    params: Dict[str, float | int]
    rules: List[RuleItem]


class HistorySummaryItem(BaseModel):
    id: int
    filename: str
    created_at: str
    mode_used: str
    method: str
    min_clip_conf: float
    processing_time_ms: float
    total_vehicles: int
    valid_vehicles: int
    uncertain_vehicles: int
    class_counts: Dict[str, int]
    thumbnail_base64: str


class HistoryListResponse(BaseModel):
    total_records: int
    aggregate_class_counts: Dict[str, int]
    items: List[HistorySummaryItem]


class HealthResponse(BaseModel):
    status: str
    model_loaded: bool
    rules_loaded: bool
    total_rules: int
    device: str
