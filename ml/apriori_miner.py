from typing import Any, Dict, List, Sequence, Set, Tuple

import numpy as np
import pandas as pd
from mlxtend.frequent_patterns import apriori, association_rules
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, classification_report, confusion_matrix, f1_score
from sklearn.tree import DecisionTreeClassifier

from ml.clip_extractor import row_to_items
from ml.config import (
    DEFAULT_MIN_CONFIDENCE,
    DEFAULT_MIN_LIFT,
    DEFAULT_MIN_SUPPORT,
    FEATURE_COLUMNS,
    GRID_CONFIDENCE_LIST,
    GRID_SUPPORT_LIST,
    SEED,
    TARGET_CLASSES,
)


def build_transaction_df(
    df_clip: pd.DataFrame, y_labels: Sequence[str] | None = None
) -> pd.DataFrame:
    """Convert CLIP feature DataFrame into a boolean transaction matrix for Apriori."""
    records = []
    for i in range(len(df_clip)):
        items = row_to_items(df_clip.iloc[i])
        rec = {it: True for it in items}
        if y_labels is not None:
            rec[f"Class_{y_labels[i]}"] = True
        records.append(rec)
    return pd.DataFrame(records).fillna(False).astype(bool)


def is_valid_class_rule(row: pd.Series) -> bool:
    """Keep only Class Association Rules (CARs) with 1 class consequent and >= 1 strong antecedent."""
    cons = list(row["consequents"])
    ants = list(row["antecedents"])
    has_strong_signal = any(
        a.startswith("NoiTroi_") or a.endswith("_Cao") for a in ants
    )
    return (
        len(cons) == 1
        and cons[0].startswith("Class_")
        and all(not a.startswith("Class_") for a in ants)
        and has_strong_signal
    )


def mine_car_rules(
    df_train_trans: pd.DataFrame,
    min_support: float = DEFAULT_MIN_SUPPORT,
    min_confidence: float = DEFAULT_MIN_CONFIDENCE,
    min_lift: float = DEFAULT_MIN_LIFT,
) -> pd.DataFrame:
    """Mine Class Association Rules (CARs) sorted by confidence, lift, support descending."""
    frequent_itemsets = apriori(
        df_train_trans, min_support=min_support, use_colnames=True
    )
    if len(frequent_itemsets) == 0:
        return pd.DataFrame(
            columns=["antecedents", "predicted_class", "support", "confidence", "lift"]
        )

    rules = association_rules(
        frequent_itemsets, metric="confidence", min_threshold=min_confidence
    )
    if len(rules) == 0:
        return pd.DataFrame(
            columns=["antecedents", "predicted_class", "support", "confidence", "lift"]
        )

    car_rules = rules[rules.apply(is_valid_class_rule, axis=1)].copy()
    car_rules = car_rules[car_rules["lift"] >= min_lift]
    if len(car_rules) == 0:
        return pd.DataFrame(
            columns=["antecedents", "predicted_class", "support", "confidence", "lift"]
        )

    car_rules = car_rules.sort_values(
        by=["confidence", "lift", "support"], ascending=False
    ).reset_index(drop=True)
    car_rules["predicted_class"] = car_rules["consequents"].apply(
        lambda x: list(x)[0].replace("Class_", "")
    )
    return car_rules


def serialize_rules(car_rules: pd.DataFrame) -> List[Dict[str, Any]]:
    """Convert CARs DataFrame into JSON-serializable list of rule dicts."""
    serialized = []
    for idx, row in car_rules.iterrows():
        serialized.append(
            {
                "id": int(idx) + 1,
                "antecedents": sorted(list(row["antecedents"])),
                "predicted_class": str(row["predicted_class"]),
                "support": round(float(row["support"]), 6),
                "confidence": round(float(row["confidence"]), 6),
                "lift": round(float(row["lift"]), 4),
            }
        )
    return serialized


def predict_from_rules(
    itemsets_list: List[Set[str]],
    rules_list: List[Dict[str, Any]],
    default_class: str,
    method: str = "best_rule",
) -> Tuple[np.ndarray, float]:
    """Predict classes for a list of transaction itemsets using serialized CARs."""
    fast_rules = [
        (
            frozenset(r["antecedents"]),
            r["predicted_class"],
            r["support"],
            r["confidence"],
            r["lift"],
        )
        for r in rules_list
    ]

    preds = []
    covered_count = 0
    for items in itemsets_list:
        matched = [r for r in fast_rules if r[0].issubset(items)]
        if not matched:
            preds.append(default_class)
        else:
            covered_count += 1
            if method == "weighted":
                scores: Dict[str, float] = {}
                for _, cls, _, conf, lift in matched:
                    scores[cls] = scores.get(cls, 0.0) + (conf * lift)
                preds.append(max(scores, key=scores.get))
            else:
                preds.append(matched[0][1])

    coverage = (covered_count / len(itemsets_list) * 100.0) if itemsets_list else 0.0
    return np.array(preds), round(coverage, 2)


def run_grid_search(
    df_train_trans: pd.DataFrame,
    test_itemsets: List[Set[str]],
    y_train: np.ndarray,
    y_test: np.ndarray,
    lift_threshold: float = DEFAULT_MIN_LIFT,
) -> List[Dict[str, Any]]:
    """Grid search over min_support and min_confidence (matching Cell 8)."""
    default_cls = str(pd.Series(y_train).mode()[0])
    records: List[Dict[str, Any]] = []

    for min_sup in GRID_SUPPORT_LIST:
        freq_items = apriori(df_train_trans, min_support=min_sup, use_colnames=True)
        if len(freq_items) == 0:
            for min_conf in GRID_CONFIDENCE_LIST:
                records.append(
                    {
                        "min_support": min_sup,
                        "min_confidence": min_conf,
                        "num_rules": 0,
                        "coverage": 0.0,
                        "accuracy": round(
                            float(accuracy_score(y_test, [default_cls] * len(y_test))) * 100,
                            2,
                        ),
                        "macro_f1": round(
                            float(
                                f1_score(
                                    y_test,
                                    [default_cls] * len(y_test),
                                    average="macro",
                                )
                            )
                            * 100,
                            2,
                        ),
                    }
                )
            continue

        base_rules = association_rules(
            freq_items, metric="confidence", min_threshold=min(GRID_CONFIDENCE_LIST)
        )
        if len(base_rules) > 0:
            base_rules = base_rules[base_rules.apply(is_valid_class_rule, axis=1)].copy()
            base_rules = base_rules[base_rules["lift"] >= lift_threshold]
            if len(base_rules) > 0:
                base_rules["predicted_class"] = base_rules["consequents"].apply(
                    lambda x: list(x)[0].replace("Class_", "")
                )
                base_rules = base_rules.sort_values(
                    by=["confidence", "lift", "support"], ascending=False
                ).reset_index(drop=True)

        for min_conf in GRID_CONFIDENCE_LIST:
            if len(base_rules) > 0:
                sub_df = base_rules[base_rules["confidence"] >= min_conf]
                sub_rules = serialize_rules(sub_df)
            else:
                sub_rules = []
            preds, cov = predict_from_rules(
                test_itemsets, sub_rules, default_cls, method="best_rule"
            )
            acc = round(float(accuracy_score(y_test, preds)) * 100, 2)
            f1_m = round(float(f1_score(y_test, preds, average="macro")) * 100, 2)
            records.append(
                {
                    "min_support": min_sup,
                    "min_confidence": min_conf,
                    "num_rules": len(sub_rules),
                    "coverage": cov,
                    "accuracy": acc,
                    "macro_f1": f1_m,
                }
            )

    records.sort(key=lambda r: (r["accuracy"], r["coverage"]), reverse=True)
    return records


def train_and_compare_baselines(
    X_train_clip: pd.DataFrame,
    X_test_clip: pd.DataFrame,
    y_train: np.ndarray,
    y_test: np.ndarray,
    apriori_best_acc: float,
    apriori_best_f1: float,
    apriori_weighted_acc: float,
    apriori_weighted_f1: float,
) -> Tuple[List[Dict[str, Any]], Dict[str, Any]]:
    """Train baseline classifiers on the same CLIP semantic features and compare."""
    X_tr = X_train_clip[FEATURE_COLUMNS].values
    X_te = X_test_clip[FEATURE_COLUMNS].values

    comparison = [
        {
            "model": "CLIP + Apriori (Best Rule - CBA)",
            "key": "apriori_best",
            "accuracy": round(apriori_best_acc, 2),
            "macro_f1": round(apriori_best_f1, 2),
            "interpretability": "Rất cao (Luật IF-THEN + Sup/Conf/Lift)",
        },
        {
            "model": "CLIP + Apriori (Weighted Voting)",
            "key": "apriori_weighted",
            "accuracy": round(apriori_weighted_acc, 2),
            "macro_f1": round(apriori_weighted_f1, 2),
            "interpretability": "Cao (Tổng hợp trọng số luật)",
        },
    ]

    baselines_spec = [
        (
            "decision_tree",
            "CLIP + Decision Tree (depth=5)",
            DecisionTreeClassifier(max_depth=5, random_state=SEED),
            "Trung bình (Cây quyết định)",
        ),
        (
            "random_forest",
            "CLIP + Random Forest",
            RandomForestClassifier(n_estimators=100, random_state=SEED),
            "Thấp (Hộp đen tập hợp)",
        ),
        (
            "logistic_regression",
            "CLIP + Logistic Regression",
            LogisticRegression(max_iter=1000, random_state=SEED),
            "Trung bình (Trọng số tuyến tính)",
        ),
    ]

    trained_models: Dict[str, Any] = {}
    for key, name, clf, interp in baselines_spec:
        clf.fit(X_tr, y_train)
        preds = clf.predict(X_te)
        trained_models[key] = clf
        comparison.append(
            {
                "model": name,
                "key": key,
                "accuracy": round(float(accuracy_score(y_test, preds)) * 100, 2),
                "macro_f1": round(
                    float(f1_score(y_test, preds, average="macro")) * 100, 2
                ),
                "interpretability": interp,
            }
        )

    return comparison, trained_models


def compute_evaluation_details(
    y_test: np.ndarray, y_pred: np.ndarray
) -> Dict[str, Any]:
    """Compute confusion matrix and per-class classification report."""
    labels_sorted = sorted(TARGET_CLASSES)
    cm = confusion_matrix(y_test, y_pred, labels=labels_sorted).tolist()
    report_dict = classification_report(
        y_test, y_pred, labels=labels_sorted, output_dict=True, zero_division=0
    )

    per_class = []
    for cls in labels_sorted:
        stats = report_dict.get(cls, {})
        per_class.append(
            {
                "class_name": cls,
                "precision": round(float(stats.get("precision", 0.0)) * 100, 2),
                "recall": round(float(stats.get("recall", 0.0)) * 100, 2),
                "f1_score": round(float(stats.get("f1-score", 0.0)) * 100, 2),
                "support": int(stats.get("support", 0)),
            }
        )

    return {
        "labels": labels_sorted,
        "confusion_matrix": cm,
        "per_class_report": per_class,
    }
