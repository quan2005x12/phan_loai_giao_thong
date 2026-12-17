import io
import json
from pathlib import Path
from unittest.mock import MagicMock

import pandas as pd
import pytest
from fastapi.testclient import TestClient
from PIL import Image

from backend.main import create_app
from ml.apriori_miner import (
    build_transaction_df,
    mine_car_rules,
    predict_from_rules,
    serialize_rules,
)
from ml.clip_extractor import row_to_items


def test_row_to_items_discretization():
    row = pd.Series(
        {
            "Oto": 0.72,
            "XeMay": 0.21,
            "XeDap": 0.02,
            "XeBuyt": 0.03,
            "XeTai": 0.02,
            "CauTruc_2Banh": 0.10,
            "CauTruc_4BanhNho": 0.80,
            "CauTruc_XeLon": 0.10,
        }
    )
    items = row_to_items(row)
    assert "Oto_Cao" in items
    assert "XeMay_TrungBinh" in items
    assert "NoiTroi_Oto" in items
    assert "CauTruc_4BanhNho" in items
    assert "XeDap_Cao" not in items


def test_mine_and_predict_car_rules():
    rows = []
    labels = []
    for _ in range(30):
        rows.append(
            {
                "Oto": 0.85,
                "XeMay": 0.05,
                "XeDap": 0.02,
                "XeBuyt": 0.04,
                "XeTai": 0.04,
                "CauTruc_2Banh": 0.05,
                "CauTruc_4BanhNho": 0.90,
                "CauTruc_XeLon": 0.05,
            }
        )
        labels.append("car")
    for _ in range(30):
        rows.append(
            {
                "Oto": 0.05,
                "XeMay": 0.05,
                "XeDap": 0.02,
                "XeBuyt": 0.83,
                "XeTai": 0.05,
                "CauTruc_2Banh": 0.02,
                "CauTruc_4BanhNho": 0.08,
                "CauTruc_XeLon": 0.90,
            }
        )
        labels.append("bus")

    df_clip = pd.DataFrame(rows)
    df_trans = build_transaction_df(df_clip, labels)
    car_rules = mine_car_rules(
        df_trans, min_support=0.1, min_confidence=0.6, min_lift=1.2
    )
    assert len(car_rules) > 0

    serialized = serialize_rules(car_rules)
    itemsets = [row_to_items(df_clip.iloc[0]), row_to_items(df_clip.iloc[-1])]
    preds_best, cov = predict_from_rules(
        itemsets, serialized, default_class="car", method="best_rule"
    )
    assert cov == 100.0
    assert list(preds_best) == ["car", "bus"]

    preds_weighted, _ = predict_from_rules(
        itemsets, serialized, default_class="car", method="weighted"
    )
    assert list(preds_weighted) == ["car", "bus"]


def test_api_endpoints_with_mocked_inference(tmp_path: Path):
    app = create_app(lazy_load_models=True)
    with TestClient(app) as client:
        # Prepare isolated rules & history services
        app.state.history_service.db_path = tmp_path / "test_history.db"
        app.state.history_service._init_db()

        app.state.rule_service.rules_data = {
            "generated_at": "2026-01-01T00:00:00Z",
            "default_class": "car",
            "params": {"min_support": 0.02, "min_confidence": 0.5, "min_lift": 1.5},
            "total_rules": 1,
            "rules": [
                {
                    "id": 1,
                    "antecedents": ["CauTruc_4BanhNho", "Oto_Cao"],
                    "predicted_class": "car",
                    "support": 0.15,
                    "confidence": 0.92,
                    "lift": 4.6,
                }
            ],
        }

        # Health endpoint
        res = client.get("/api/v1/health")
        assert res.status_code == 200
        assert res.json()["rules_loaded"] is True

        # Rules endpoint
        res_rules = client.get("/api/v1/rules?predicted_class=car")
        assert res_rules.status_code == 200
        assert res_rules.json()["filtered_count"] == 1

        # Mock inference service so test runs fast without downloading weights
        mock_result = {
            "history_id": None,
            "filename": "sample.jpg",
            "mode_used": "crop",
            "method": "best_rule",
            "min_clip_conf": 0.45,
            "processing_time_ms": 12.5,
            "image_width": 100,
            "image_height": 100,
            "annotated_image_base64": "data:image/jpeg;base64,/9j/4AAQ",
            "total_vehicles": 1,
            "valid_vehicles": 1,
            "uncertain_vehicles": 0,
            "class_counts": {"car": 1},
            "vehicles": [
                {
                    "index": 1,
                    "bbox": [0, 0, 100, 100],
                    "crop_image_base64": "data:image/jpeg;base64,/9j/4AAQ",
                    "predicted_class": "car",
                    "predicted_label_vi": "Ô tô con",
                    "color": "#38bdf8",
                    "is_uncertain": False,
                    "max_clip_prob": 0.91,
                    "clip_type_probs": {
                        "Oto": 0.91,
                        "XeMay": 0.02,
                        "XeDap": 0.01,
                        "XeBuyt": 0.03,
                        "XeTai": 0.03,
                    },
                    "clip_struct_probs": {
                        "CauTruc_2Banh": 0.02,
                        "CauTruc_4BanhNho": 0.92,
                        "CauTruc_XeLon": 0.06,
                    },
                    "transaction_items": ["CauTruc_4BanhNho", "NoiTroi_Oto", "Oto_Cao"],
                    "matched_rules": [
                        {
                            "id": 1,
                            "antecedents": ["CauTruc_4BanhNho", "Oto_Cao"],
                            "predicted_class": "car",
                            "predicted_label_vi": "Ô tô con",
                            "support": 0.15,
                            "confidence": 0.92,
                            "lift": 4.6,
                        }
                    ],
                    "total_matched_rules": 1,
                    "rf_reference_class": "car",
                    "rf_reference_label_vi": "Ô tô con",
                }
            ],
        }
        app.state.inference_service.predict_image = MagicMock(
            return_value=(mock_result, "data:image/jpeg;base64,/9j/4AAQ")
        )

        # Create dummy JPEG bytes
        img = Image.new("RGB", (100, 100), color=(20, 40, 80))
        buf = io.BytesIO()
        img.save(buf, format="JPEG")
        buf.seek(0)

        res_pred = client.post(
            "/api/v1/predictions/image",
            files={"file": ("sample.jpg", buf, "image/jpeg")},
            data={"mode": "auto", "method": "best_rule", "min_clip_conf": "0.45"},
        )
        assert res_pred.status_code == 200
        body = res_pred.json()
        assert body["history_id"] is not None
        assert body["vehicles"][0]["predicted_class"] == "car"

        # History list & detail & delete
        res_hist = client.get("/api/v1/history")
        assert res_hist.status_code == 200
        assert res_hist.json()["total_records"] == 1

        hid = body["history_id"]
        res_detail = client.get(f"/api/v1/history/{hid}")
        assert res_detail.status_code == 200

        res_del = client.delete(f"/api/v1/history/{hid}")
        assert res_del.status_code == 204

        # Invalid extension rejected
        res_bad = client.post(
            "/api/v1/predictions/image",
            files={"file": ("malware.exe", b"1234", "application/octet-stream")},
        )
        assert res_bad.status_code == 400
