import argparse
import json
import time
from datetime import datetime, timezone

import joblib
import numpy as np
import pandas as pd
from sklearn.metrics import accuracy_score, f1_score

from ml.apriori_miner import (
    build_transaction_df,
    compute_evaluation_details,
    mine_car_rules,
    predict_from_rules,
    run_grid_search,
    serialize_rules,
    train_and_compare_baselines,
)
from ml.clip_extractor import CLIPFeatureExtractor, row_to_items
from ml.config import (
    ARTIFACTS_DIR,
    CLIP_MODEL_ID,
    DEFAULT_MIN_CONFIDENCE,
    DEFAULT_MIN_LIFT,
    DEFAULT_MIN_SUPPORT,
    SEED,
)
from ml.data_loader import load_and_clean_dataset


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Huấn luyện pipeline CLIP + Apriori (CARs) cho hệ thống phân loại giao thông."
    )
    parser.add_argument(
        "--max-per-class",
        type=int,
        default=200,
        help="Số ảnh tối đa mỗi lớp (mặc định 200 để train nhanh trên CPU; dùng 1000 để chạy full như Colab).",
    )
    parser.add_argument(
        "--batch-size",
        type=int,
        default=32,
        help="Batch size khi trích xuất đặc trưng CLIP (mặc định 32).",
    )
    parser.add_argument(
        "--min-support",
        type=float,
        default=DEFAULT_MIN_SUPPORT,
        help="Ngưỡng Min Support cho Apriori.",
    )
    parser.add_argument(
        "--min-confidence",
        type=float,
        default=DEFAULT_MIN_CONFIDENCE,
        help="Ngưỡng Min Confidence cho Apriori.",
    )
    parser.add_argument(
        "--min-lift",
        type=float,
        default=DEFAULT_MIN_LIFT,
        help="Ngưỡng Min Lift cho Apriori.",
    )
    parser.add_argument(
        "--force-extract",
        action="store_true",
        help="Bỏ qua cache đặc trưng CLIP nếu đã tồn tại và trích xuất lại từ đầu.",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    t0 = time.time()
    ARTIFACTS_DIR.mkdir(parents=True, exist_ok=True)

    train_cache = ARTIFACTS_DIR / f"clip_features_train_{args.max_per_class}.csv"
    test_cache = ARTIFACTS_DIR / f"clip_features_test_{args.max_per_class}.csv"
    meta_cache = ARTIFACTS_DIR / f"dataset_summary_{args.max_per_class}.json"

    if (
        not args.force_extract
        and train_cache.exists()
        and test_cache.exists()
        and meta_cache.exists()
    ):
        print(f"Tìm thấy cache đặc trưng CLIP cho max_per_class={args.max_per_class}. Đang nạp...")
        X_train_full = pd.read_csv(train_cache)
        X_test_full = pd.read_csv(test_cache)
        with open(meta_cache, "r", encoding="utf-8") as f:
            dataset_summary = json.load(f)
        y_train = X_train_full["label"].values
        y_test = X_test_full["label"].values
        X_train_clip = X_train_full.drop(columns=["label"])
        X_test_clip = X_test_full.drop(columns=["label"])
    else:
        train_df, test_df, dataset_summary = load_and_clean_dataset(
            max_per_class=args.max_per_class, seed=SEED
        )
        extractor = CLIPFeatureExtractor(model_id=CLIP_MODEL_ID)
        print(f"Đang trích xuất CLIP trên thiết bị: {extractor.device.upper()}")
        print("1. Trích xuất tập Train:")
        X_train_clip = extractor.extract_dataset(train_df, batch_size=args.batch_size)
        y_train = train_df["label"].values

        print("2. Trích xuất tập Test:")
        X_test_clip = extractor.extract_dataset(test_df, batch_size=args.batch_size)
        y_test = test_df["label"].values

        # Cache to disk so future Apriori re-runs take seconds
        train_out = X_train_clip.copy()
        train_out["label"] = y_train
        train_out.to_csv(train_cache, index=False)

        test_out = X_test_clip.copy()
        test_out["label"] = y_test
        test_out.to_csv(test_cache, index=False)

        with open(meta_cache, "w", encoding="utf-8") as f:
            json.dump(dataset_summary, f, ensure_ascii=False, indent=2)
        print(f"Đã lưu cache đặc trưng CLIP vào {ARTIFACTS_DIR}")

    # Step 2: Discretization & Apriori CARs mining
    print("\nĐang rời rạc hóa đặc trưng và khai phá luật Apriori (CARs)...")
    df_train_trans = build_transaction_df(X_train_clip, y_train)
    test_itemsets = [row_to_items(X_test_clip.iloc[i]) for i in range(len(X_test_clip))]
    default_class = str(pd.Series(y_train).mode()[0])

    car_rules_df = mine_car_rules(
        df_train_trans,
        min_support=args.min_support,
        min_confidence=args.min_confidence,
        min_lift=args.min_lift,
    )
    serialized_rules = serialize_rules(car_rules_df)
    print(f"Tổng số luật CARs khai phá được: {len(serialized_rules)}")

    # Step 3: Evaluation
    y_pred_best, cov_best = predict_from_rules(
        test_itemsets, serialized_rules, default_class, method="best_rule"
    )
    y_pred_weighted, cov_weighted = predict_from_rules(
        test_itemsets, serialized_rules, default_class, method="weighted"
    )

    acc_best = float(accuracy_score(y_test, y_pred_best)) * 100.0
    f1_best = float(f1_score(y_test, y_pred_best, average="macro")) * 100.0
    acc_weighted = float(accuracy_score(y_test, y_pred_weighted)) * 100.0
    f1_weighted = float(f1_score(y_test, y_pred_weighted, average="macro")) * 100.0

    print("=" * 60)
    print(f"Coverage (Best Rule - CBA)       : {cov_best:.2f}%")
    print(f"Accuracy (Best Rule - CBA)       : {acc_best:.2f}% | Macro F1: {f1_best:.2f}%")
    print(f"Accuracy (Weighted Voting)       : {acc_weighted:.2f}% | Macro F1: {f1_weighted:.2f}%")
    print("=" * 60)

    eval_details = compute_evaluation_details(y_test, y_pred_best)

    # Step 4: Grid Search & Baseline Comparison
    print("\nĐang chạy Grid Search (min_support x min_confidence)...")
    grid_search_results = run_grid_search(
        df_train_trans, test_itemsets, y_train, y_test, lift_threshold=args.min_lift
    )

    print("Đang huấn luyện các mô hình đối chứng (Decision Tree, Random Forest, Logistic Regression)...")
    baseline_comparison, trained_baselines = train_and_compare_baselines(
        X_train_clip,
        X_test_clip,
        y_train,
        y_test,
        apriori_best_acc=acc_best,
        apriori_best_f1=f1_best,
        apriori_weighted_acc=acc_weighted,
        apriori_weighted_f1=f1_weighted,
    )

    # Step 5: Save production artifacts
    rules_payload = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "default_class": default_class,
        "params": {
            "min_support": args.min_support,
            "min_confidence": args.min_confidence,
            "min_lift": args.min_lift,
            "max_per_class": args.max_per_class,
        },
        "total_rules": len(serialized_rules),
        "rules": serialized_rules,
    }
    with open(ARTIFACTS_DIR / "car_rules.json", "w", encoding="utf-8") as f:
        json.dump(rules_payload, f, ensure_ascii=False, indent=2)

    rules_per_class = {}
    for r in serialized_rules:
        cls = r["predicted_class"]
        rules_per_class[cls] = rules_per_class.get(cls, 0) + 1

    metrics_payload = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "training_duration_sec": round(time.time() - t0, 2),
        "clip_model_id": CLIP_MODEL_ID,
        "dataset_summary": dataset_summary,
        "apriori_params": {
            "min_support": args.min_support,
            "min_confidence": args.min_confidence,
            "min_lift": args.min_lift,
        },
        "apriori_summary": {
            "total_rules": len(serialized_rules),
            "rules_per_class": rules_per_class,
            "coverage": cov_best,
            "accuracy_best_rule": round(acc_best, 2),
            "macro_f1_best_rule": round(f1_best, 2),
            "accuracy_weighted": round(acc_weighted, 2),
            "macro_f1_weighted": round(f1_weighted, 2),
        },
        "evaluation": eval_details,
        "grid_search": grid_search_results,
        "baseline_comparison": baseline_comparison,
    }
    with open(ARTIFACTS_DIR / "metrics.json", "w", encoding="utf-8") as f:
        json.dump(metrics_payload, f, ensure_ascii=False, indent=2)

    joblib.dump(trained_baselines, ARTIFACTS_DIR / "baselines.joblib")

    print(f"\nHoàn tất huấn luyện trong {round(time.time() - t0, 1)}s!")
    print(f"Đã xuất artifacts tại: {ARTIFACTS_DIR}")


if __name__ == "__main__":
    main()
