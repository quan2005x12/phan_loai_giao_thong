import base64
import io
import time
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import joblib
import numpy as np
from PIL import Image, ImageDraw
from ultralytics import YOLO

from backend.services.rule_service import RuleAndAnalyticsService
from ml.clip_extractor import CLIPFeatureExtractor, row_to_items
from ml.config import (
    ARTIFACTS_DIR,
    CLASS_COLORS,
    CLASS_LABELS_VI,
    CLIP_MODEL_ID,
    DEFAULT_MIN_CLIP_CONF,
    FEATURE_COLUMNS,
    STRUCT_KEYS,
    TYPE_KEYS,
    VEHICLE_COCO_IDS,
    YOLO_MODEL_NAME,
)


def pil_to_base64_jpeg(img: Image.Image, quality: int = 85, max_width: Optional[int] = None) -> str:
    """Encode PIL Image into a base64 JPEG data URL."""
    out = img.convert("RGB")
    if max_width and out.width > max_width:
        ratio = max_width / float(out.width)
        new_h = max(1, int(out.height * ratio))
        out = out.resize((max_width, new_h), Image.Resampling.LANCZOS)
    buf = io.BytesIO()
    out.save(buf, format="JPEG", quality=quality)
    b64 = base64.b64encode(buf.getvalue()).decode("ascii")
    return f"data:image/jpeg;base64,{b64}"


class TrafficInferenceService:
    """
    Production inference service implementing the notebook pipeline:
    YOLOv8s (Agnostic NMS) -> CLIP Semantic Features -> Apriori CARs (+ RF reference).
    """

    def __init__(
        self,
        rule_service: RuleAndAnalyticsService,
        artifacts_dir: Path = ARTIFACTS_DIR,
        lazy_load: bool = True,
    ):
        self.rule_service = rule_service
        self.artifacts_dir = artifacts_dir
        self.clip_extractor: Optional[CLIPFeatureExtractor] = None
        self.yolo_detector: Optional[YOLO] = None
        self.rf_model: Any = None
        self._loaded = False

        if not lazy_load:
            self.load_models()

    @property
    def is_loaded(self) -> bool:
        return self._loaded

    @property
    def device(self) -> str:
        if self.clip_extractor is not None:
            return self.clip_extractor.device
        return "cpu"

    def load_models(self) -> None:
        if self._loaded:
            return
        print(f"Đang nạp CLIP ({CLIP_MODEL_ID}) và YOLOv8s ({YOLO_MODEL_NAME})...")
        self.clip_extractor = CLIPFeatureExtractor(model_id=CLIP_MODEL_ID)
        self.yolo_detector = YOLO(YOLO_MODEL_NAME)

        baselines_path = self.artifacts_dir / "baselines.joblib"
        if baselines_path.exists():
            baselines = joblib.load(baselines_path)
            self.rf_model = baselines.get("random_forest")

        self._loaded = True
        print(f"Nạp mô hình thành công trên {self.device.upper()}!")

    def _classify_crop(
        self,
        pil_crop: Image.Image,
        min_clip_conf: float,
        method: str,
    ) -> Dict[str, Any]:
        assert self.clip_extractor is not None
        df_feat = self.clip_extractor.extract_batch([pil_crop])
        row = df_feat.iloc[0]

        clip_type_probs = {k: round(float(row[k]), 4) for k in TYPE_KEYS}
        clip_struct_probs = {k: round(float(row[k]), 4) for k in STRUCT_KEYS}
        max_prob = float(max(clip_type_probs.values()))
        items = row_to_items(row)

        rf_cls = None
        if self.rf_model is not None:
            vec = np.array([[float(row[col]) for col in FEATURE_COLUMNS]])
            rf_cls = str(self.rf_model.predict(vec)[0])

        if max_prob < min_clip_conf:
            return {
                "predicted_class": "Khong_Ro",
                "is_uncertain": True,
                "max_clip_prob": round(max_prob, 4),
                "clip_type_probs": clip_type_probs,
                "clip_struct_probs": clip_struct_probs,
                "transaction_items": sorted(list(items)),
                "matched_rules": [],
                "total_matched_rules": 0,
                "rf_reference_class": rf_cls,
            }

        raw_rules = self.rule_service.get_raw_rules()
        matched = [
            r for r in raw_rules if frozenset(r["antecedents"]).issubset(items)
        ]

        if not matched:
            pred_cls = self.rule_service.default_class
        elif method == "weighted":
            scores: Dict[str, float] = {}
            for r in matched:
                cls = r["predicted_class"]
                scores[cls] = scores.get(cls, 0.0) + (
                    float(r["confidence"]) * float(r["lift"])
                )
            pred_cls = max(scores, key=scores.get)
        else:
            pred_cls = matched[0]["predicted_class"]

        formatted_rules = [
            {
                "id": r["id"],
                "antecedents": r["antecedents"],
                "predicted_class": r["predicted_class"],
                "predicted_label_vi": CLASS_LABELS_VI.get(
                    r["predicted_class"], r["predicted_class"]
                ),
                "support": round(float(r["support"]), 4),
                "confidence": round(float(r["confidence"]), 4),
                "lift": round(float(r["lift"]), 2),
            }
            for r in matched[:10]
        ]

        return {
            "predicted_class": pred_cls,
            "is_uncertain": False,
            "max_clip_prob": round(max_prob, 4),
            "clip_type_probs": clip_type_probs,
            "clip_struct_probs": clip_struct_probs,
            "transaction_items": sorted(list(items)),
            "matched_rules": formatted_rules,
            "total_matched_rules": len(matched),
            "rf_reference_class": rf_cls,
        }

    def predict_image(
        self,
        image: Image.Image,
        filename: str,
        mode: str = "auto",
        method: str = "best_rule",
        min_clip_conf: float = DEFAULT_MIN_CLIP_CONF,
    ) -> Tuple[Dict[str, Any], str]:
        """
        Run full inference pipeline on a PIL image.
        Returns (response_dict, thumbnail_base64).
        """
        if not self._loaded:
            self.load_models()

        t0 = time.perf_counter()
        orig_img = image.convert("RGB")
        w, h = orig_img.size

        boxes: List[Tuple[int, int, Tuple[int, int, int, int]]] = []
        if mode != "crop":
            assert self.yolo_detector is not None
            min_area_px = max(250, int((w * h) * 0.0015))
            yolo_res = self.yolo_detector.predict(
                orig_img,
                conf=0.25,
                iou=0.45,
                agnostic_nms=True,
                imgsz=960,
                verbose=False,
            )[0]
            for box in yolo_res.boxes:
                cls_id = int(box.cls[0])
                if cls_id in VEHICLE_COCO_IDS:
                    x1, y1, x2, y2 = map(int, box.xyxy[0].tolist())
                    area = max(0, x2 - x1) * max(0, y2 - y1)
                    if area >= min_area_px:
                        boxes.append((area, cls_id, (x1, y1, x2, y2)))

        annotated_img = orig_img.copy()
        draw = ImageDraw.Draw(annotated_img)
        vehicles: List[Dict[str, Any]] = []
        class_counts: Dict[str, int] = {}
        uncertain_count = 0

        if boxes and mode != "crop":
            mode_used = "street"
            boxes.sort(key=lambda b: b[0], reverse=True)
            for idx, (_, cls_id, (x1, y1, x2, y2)) in enumerate(boxes):
                pad_x = int((x2 - x1) * 0.08)
                pad_top = (
                    int((y2 - y1) * 0.25)
                    if cls_id in (1, 3)
                    else int((y2 - y1) * 0.08)
                )
                pad_bot = int((y2 - y1) * 0.08)
                crop_box = (
                    max(0, x1 - pad_x),
                    max(0, y1 - pad_top),
                    min(w, x2 + pad_x),
                    min(h, y2 + pad_bot),
                )
                crop_img = orig_img.crop(crop_box)
                cls_res = self._classify_crop(crop_img, min_clip_conf, method)

                pred_cls = cls_res["predicted_class"]
                color = CLASS_COLORS.get(pred_cls, "#38bdf8")
                label_vi = CLASS_LABELS_VI.get(pred_cls, pred_cls)

                if cls_res["is_uncertain"]:
                    uncertain_count += 1
                    tag = f"#{idx + 1}: ?"
                    width_px = 2
                else:
                    class_counts[pred_cls] = class_counts.get(pred_cls, 0) + 1
                    tag = f"#{idx + 1}: {pred_cls} ({int(cls_res['max_clip_prob'] * 100)}%)"
                    width_px = 3

                draw.rectangle([x1, y1, x2, y2], outline=color, width=width_px)
                text_y = max(0, y1 - 18)
                draw.rectangle(
                    [x1, text_y, min(w, x1 + len(tag) * 7 + 10), text_y + 18],
                    fill=color,
                )
                draw.text((x1 + 5, text_y + 3), tag, fill="#0f172a")

                rf_cls = cls_res["rf_reference_class"]
                vehicles.append(
                    {
                        "index": idx + 1,
                        "bbox": [x1, y1, x2, y2],
                        "crop_image_base64": pil_to_base64_jpeg(
                            crop_img, quality=85, max_width=360
                        ),
                        "predicted_class": pred_cls,
                        "predicted_label_vi": label_vi,
                        "color": color,
                        "is_uncertain": cls_res["is_uncertain"],
                        "max_clip_prob": cls_res["max_clip_prob"],
                        "clip_type_probs": cls_res["clip_type_probs"],
                        "clip_struct_probs": cls_res["clip_struct_probs"],
                        "transaction_items": cls_res["transaction_items"],
                        "matched_rules": cls_res["matched_rules"],
                        "total_matched_rules": cls_res["total_matched_rules"],
                        "rf_reference_class": rf_cls,
                        "rf_reference_label_vi": CLASS_LABELS_VI.get(rf_cls, rf_cls)
                        if rf_cls
                        else None,
                    }
                )
        else:
            mode_used = "crop"
            cls_res = self._classify_crop(orig_img, min_clip_conf, method)
            pred_cls = cls_res["predicted_class"]
            color = CLASS_COLORS.get(pred_cls, "#38bdf8")
            label_vi = CLASS_LABELS_VI.get(pred_cls, pred_cls)
            if cls_res["is_uncertain"]:
                uncertain_count = 1
            else:
                class_counts[pred_cls] = 1

            draw.rectangle([2, 2, w - 3, h - 3], outline=color, width=4)
            rf_cls = cls_res["rf_reference_class"]
            vehicles.append(
                {
                    "index": 1,
                    "bbox": [0, 0, w, h],
                    "crop_image_base64": pil_to_base64_jpeg(
                        orig_img, quality=85, max_width=400
                    ),
                    "predicted_class": pred_cls,
                    "predicted_label_vi": label_vi,
                    "color": color,
                    "is_uncertain": cls_res["is_uncertain"],
                    "max_clip_prob": cls_res["max_clip_prob"],
                    "clip_type_probs": cls_res["clip_type_probs"],
                    "clip_struct_probs": cls_res["clip_struct_probs"],
                    "transaction_items": cls_res["transaction_items"],
                    "matched_rules": cls_res["matched_rules"],
                    "total_matched_rules": cls_res["total_matched_rules"],
                    "rf_reference_class": rf_cls,
                    "rf_reference_label_vi": CLASS_LABELS_VI.get(rf_cls, rf_cls)
                    if rf_cls
                    else None,
                }
            )

        elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 1)
        annotated_b64 = pil_to_base64_jpeg(annotated_img, quality=88, max_width=1280)
        thumb_b64 = pil_to_base64_jpeg(annotated_img, quality=75, max_width=320)

        response = {
            "history_id": None,
            "filename": filename,
            "mode_used": mode_used,
            "method": method,
            "min_clip_conf": min_clip_conf,
            "processing_time_ms": elapsed_ms,
            "image_width": w,
            "image_height": h,
            "annotated_image_base64": annotated_b64,
            "total_vehicles": len(vehicles),
            "valid_vehicles": len(vehicles) - uncertain_count,
            "uncertain_vehicles": uncertain_count,
            "class_counts": class_counts,
            "vehicles": vehicles,
        }
        return response, thumb_b64
