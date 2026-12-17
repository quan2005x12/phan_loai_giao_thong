import json
from pathlib import Path
from typing import Any, Dict, List, Optional

from ml.config import ARTIFACTS_DIR, CLASS_LABELS_VI, TARGET_CLASSES


class RuleAndAnalyticsService:
    """Loads and serves mined Apriori CARs and model evaluation metrics."""

    def __init__(self, artifacts_dir: Path = ARTIFACTS_DIR):
        self.artifacts_dir = artifacts_dir
        self.rules_data: Dict[str, Any] = {
            "generated_at": None,
            "default_class": TARGET_CLASSES[0],
            "params": {},
            "total_rules": 0,
            "rules": [],
        }
        self.metrics_data: Dict[str, Any] = {}
        self.reload()

    def reload(self) -> None:
        rules_path = self.artifacts_dir / "car_rules.json"
        if rules_path.exists():
            with open(rules_path, "r", encoding="utf-8") as f:
                self.rules_data = json.load(f)

        metrics_path = self.artifacts_dir / "metrics.json"
        if metrics_path.exists():
            with open(metrics_path, "r", encoding="utf-8") as f:
                self.metrics_data = json.load(f)

    @property
    def is_ready(self) -> bool:
        return len(self.rules_data.get("rules", [])) > 0

    @property
    def default_class(self) -> str:
        return str(self.rules_data.get("default_class", TARGET_CLASSES[0]))

    def get_raw_rules(self) -> List[Dict[str, Any]]:
        return self.rules_data.get("rules", [])

    def list_rules(
        self,
        predicted_class: Optional[str] = None,
        search: Optional[str] = None,
        min_confidence: Optional[float] = None,
        min_lift: Optional[float] = None,
        sort_by: str = "confidence",
    ) -> Dict[str, Any]:
        rules = self.get_raw_rules()
        filtered = []
        search_lower = search.strip().lower() if search else None

        for r in rules:
            if predicted_class and predicted_class != "all":
                if r["predicted_class"] != predicted_class:
                    continue
            if min_confidence is not None and r["confidence"] < min_confidence:
                continue
            if min_lift is not None and r["lift"] < min_lift:
                continue
            if search_lower:
                joined_ants = " ".join(r["antecedents"]).lower()
                if (
                    search_lower not in joined_ants
                    and search_lower not in r["predicted_class"].lower()
                ):
                    continue
            filtered.append(
                {
                    **r,
                    "predicted_label_vi": CLASS_LABELS_VI.get(
                        r["predicted_class"], r["predicted_class"]
                    ),
                }
            )

        if sort_by in ("confidence", "lift", "support"):
            filtered.sort(key=lambda x: x[sort_by], reverse=True)

        return {
            "generated_at": self.rules_data.get("generated_at"),
            "default_class": self.default_class,
            "total_rules": len(rules),
            "filtered_count": len(filtered),
            "params": self.rules_data.get("params", {}),
            "rules": filtered,
        }

    def get_analytics(self) -> Dict[str, Any]:
        if not self.metrics_data:
            return {
                "ready": False,
                "message": "Chưa có dữ liệu huấn luyện (metrics.json). Vui lòng chạy ml/train.py.",
            }
        return {
            "ready": True,
            "class_labels_vi": CLASS_LABELS_VI,
            **self.metrics_data,
        }
