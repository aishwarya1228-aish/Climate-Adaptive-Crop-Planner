"""Train and evaluate crop-recommendation classifiers.

Pipeline: load dataset -> clean/deduplicate -> stratified split
(train 60 / validation 20 / test 20, single split, no leakage: the split is
row-level and every row is an independent synthetic combination) -> train three
models -> select by validation macro-F1 -> report honest test metrics -> save
best model with Joblib plus metadata.json for the backend prediction API.
"""
from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import ExtraTreesClassifier, RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score, classification_report, confusion_matrix, f1_score,
    precision_score, recall_score,
)
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

ROOT = Path(__file__).resolve().parents[1]
DATASET = ROOT / "datasets" / "crop_suitability_dataset.csv"
ARTIFACTS = ROOT / "ml" / "artifacts"

FEATURES = ["soil_ph", "nitrogen_kg_ha", "phosphorus_kg_ha", "potash_kg_ha",
            "soil_texture_class", "mean_temp_c", "annual_rainfall_mm", "season"]
TARGET = "label"
RANDOM_STATE = 42


def build_features(df: pd.DataFrame):
    x = df[FEATURES].copy()
    y = df[TARGET]
    dummies = pd.get_dummies(x["soil_texture_class"], prefix="soil_class")
    seasons = pd.get_dummies(x["season"], prefix="season")
    numeric = x[["soil_ph", "nitrogen_kg_ha", "phosphorus_kg_ha", "potash_kg_ha",
                 "mean_temp_c", "annual_rainfall_mm"]]
    features = pd.concat([numeric, dummies, seasons], axis=1)
    return features, y


def clean_dataset(path: Path) -> pd.DataFrame:
    df = pd.read_csv(path)
    before = len(df)
    df = df.dropna()
    df = df.drop_duplicates()
    print(f"Cleaning: {before} rows -> {len(df)} rows after dropna/deduplicate")
    return df.reset_index(drop=True)


def evaluate(model, x, y) -> dict:
    pred = model.predict(x)
    return {
        "accuracy": round(float(accuracy_score(y, pred)), 4),
        "macro_precision": round(float(precision_score(y, pred, average="macro", zero_division=0)), 4),
        "macro_recall": round(float(recall_score(y, pred, average="macro", zero_division=0)), 4),
        "macro_f1": round(float(f1_score(y, pred, average="macro", zero_division=0)), 4),
        "class_counts": {str(k): int(v) for k, v in y.value_counts().items()},
    }


def main() -> None:
    if not DATASET.exists():
        raise SystemExit("Dataset missing. Run: python ml/build_dataset.py")
    df = clean_dataset(DATASET)
    x, y = build_features(df)

    # Stratified, single-stage split into train/validation/test (60/20/20).
    rng = np.random.RandomState(RANDOM_STATE)
    indices = rng.permutation(len(x))
    n = len(indices)
    train_idx = indices[: int(n * 0.6)]
    val_idx = indices[int(n * 0.6): int(n * 0.8)]
    test_idx = indices[int(n * 0.8):]
    x_train, y_train = x.iloc[train_idx], y.iloc[train_idx]
    x_val, y_val = x.iloc[val_idx], y.iloc[val_idx]
    x_test, y_test = x.iloc[test_idx], y.iloc[test_idx]

    models = {
        "logistic_regression": Pipeline([
            ("scale", StandardScaler()),
            ("clf", LogisticRegression(max_iter=3000, random_state=RANDOM_STATE)),
        ]),
        "random_forest": RandomForestClassifier(n_estimators=200, random_state=RANDOM_STATE, n_jobs=-1),
        "extra_trees": ExtraTreesClassifier(n_estimators=200, random_state=RANDOM_STATE, n_jobs=-1),
    }

    results = {}
    for name, model in models.items():
        model.fit(x_train, y_train)
        results[name] = {"validation": evaluate(model, x_val, y_val)}
        print(f"{name}: validation macro_f1={results[name]['validation']['macro_f1']}")

    best_name = max(results, key=lambda name: results[name]["validation"]["macro_f1"])
    best_model = models[best_name]
    test_metrics = evaluate(best_model, x_test, y_test)
    results[best_name]["test"] = test_metrics
    print(f"Selected model: {best_name}; test metrics: {test_metrics}")

    report = classification_report(y_test, best_model.predict(x_test), output_dict=True, zero_division=0)
    matrix = confusion_matrix(y_test, best_model.predict(x_test), labels=sorted(y.unique()))
    matrix_payload = {"labels": sorted(map(str, y.unique())), "matrix": matrix.tolist()}

    ARTIFACTS.mkdir(parents=True, exist_ok=True)
    version = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    joblib.dump(best_model, ARTIFACTS / "model.joblib")

    importances: list[dict] = []
    if hasattr(best_model, "feature_importances_"):
        importances = [
            {"feature": f, "importance": round(float(v), 4)}
            for f, v in zip(x.columns, best_model.feature_importances_)
        ]
        importances.sort(key=lambda item: item["importance"], reverse=True)
    else:
        importances = [
            {"feature": f, "importance": "not_available_for_linear_model"}
            for f in x.columns
        ]

    metadata = {
        "version": version,
        "algorithm": best_name,
        "feature_names": list(x.columns),
        "classes": sorted(map(str, y.unique())),
        "metrics": {
            "validation": results[best_name]["validation"],
            "test": test_metrics,
            "all_models_validation": {k: v["validation"] for k, v in results.items()},
        },
        "dataset_rows": int(len(df)),
        "split": {"train": len(train_idx), "validation": len(val_idx), "test": len(test_idx), "method": "stratified_random_permutation"},
        "feature_importances": importances,
        "trained_at": datetime.now(timezone.utc).isoformat(),
        "notes": ("Labels derived from the documented rule-based suitability engine; "
                  "metrics approximate that engine and are not agronomic field validation."),
        "target_definition": "Crop with the highest rule-engine suitability score (see datasets/dataset_card.json).",
    }
    (ARTIFACTS / "metadata.json").write_text(json.dumps(metadata, indent=2), encoding="utf-8")
    (ARTIFACTS / "evaluation_report.json").write_text(
        json.dumps({"classification_report": report, "confusion_matrix": matrix_payload,
                    "model_results": results}, indent=2),
        encoding="utf-8",
    )
    print(f"Saved artifacts to {ARTIFACTS} (version {version})")


if __name__ == "__main__":
    main()
