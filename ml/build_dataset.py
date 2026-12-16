"""Build the crop-recommendation training dataset.

Label provenance (important, stated honestly):
- Features are generated from the documented soil fertility classes, district
  geography and crop requirement ranges shipped in backend/app/seed/data.
- The label is the crop with the highest rule-engine suitability score for
  each feature combination. The rule engine (backend
  app/services/recommendation_engine.py) is a transparent, documented agronomic
  scoring model, NOT field-trial ground truth. Therefore the ML model learns to
  approximate the documented engine; reported metrics measure that
  approximation and must never be presented as agronomic validation accuracy.

Output: datasets/crop_suitability_dataset.csv + datasets/dataset_card.json
"""
from __future__ import annotations

import itertools
import json
import random
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
BACKEND = ROOT / "backend"
sys.path.insert(0, str(BACKEND))

from app.services.recommendation_engine import (  # noqa: E402
    npk_class, nutrient_ratio, build_recommendations, score_crop,
)

DATA_DIR = BACKEND / "app" / "seed" / "data"
OUT_DIR = ROOT / "datasets"

PH_GRID = [4.8, 5.5, 6.0, 6.5, 7.0, 7.5, 8.0, 8.5]
N_GRID = [140, 280, 420, 560, 700]
P_GRID = [14, 28, 42, 56, 70]
K_GRID = [60, 118, 200, 300, 420]
SOIL_TYPES = ["clay", "alluvial", "silt loam", "sandy loam", "red loam", "black cotton", "deep loam", "laterite"]
TEMP_GRID = [18, 22, 25, 28, 31, 34, 36]
RAINFALL_GRID = [300, 500, 700, 900, 1100, 1400, 1800]
SEASONS = ["Kharif", "Rabi", "Summer"]

rng = random.Random(42)


def load_crops() -> list[dict]:
    crops = json.loads((DATA_DIR / "crops.json").read_text(encoding="utf-8"))
    out = []
    for index, crop in enumerate(crops, start=1):
        req = crop["requirement"]
        out.append({
            "id": index, "code": crop["code"], "name": crop["name"], "name_ta": crop["name_ta"],
            "category": crop["category"], "seasons": crop["seasons"], "requirement": req,
        })
    return out


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    crops = load_crops()
    districts = json.loads((DATA_DIR / "districts.json").read_text(encoding="utf-8"))

    rows = []
    combinations = list(itertools.product(
        PH_GRID, N_GRID, P_GRID, K_GRID, SOIL_TYPES, TEMP_GRID, RAINFALL_GRID, SEASONS,
    ))
    rng.shuffle(combinations)
    combinations = combinations[:12000]

    for ph, n, p, k, soil_type, temp, rainfall, season in combinations:
        soil = {"ph": ph, "nitrogen_kg_ha": n, "phosphorus_kg_ha": p, "potash_kg_ha": k,
                "soil_type": soil_type, "source": "measured_lab"}
        climate = {"mean_temp_c": temp, "annual_rainfall_mm": rainfall, "data_type": "forecast"}
        ranked = build_recommendations(crops, soil, climate)
        top = ranked[0]
        rows.append({
            "soil_ph": ph,
            "nitrogen_kg_ha": n,
            "phosphorus_kg_ha": p,
            "potash_kg_ha": k,
            "soil_texture_class": soil_type,
            "mean_temp_c": temp,
            "annual_rainfall_mm": rainfall,
            "season": season,
            "top_suitability_score": top["score"],
            "label": top["crop_code"],
        })

    df = pd.DataFrame(rows)
    path = OUT_DIR / "crop_suitability_dataset.csv"
    df.to_csv(path, index=False)

    card = {
        "name": "crop_suitability_dataset",
        "rows": len(df),
        "label_column": "label",
        "label_definition": ("Crop with the highest documented rule-engine suitability score "
                              "for the sample's soil/climate/season features (engine in "
                              "backend/app/services/recommendation_engine.py)."),
        "feature_sources": {
            "soil_ph_npk": "Sampled fertility-class grids derived from documented Indian soil-test rating conventions (docs/DATA_SOURCES.md).",
            "soil_texture_class": "Enumerated common Tamil Nadu soil texture classes (reference list).",
            "mean_temp_c": "Sampled values spanning crop requirement temperature ranges.",
            "annual_rainfall_mm": "Sampled values spanning crop requirement rainfall ranges.",
            "season": "Kharif / Rabi / Summer agronomic seasons.",
        },
        "limitations": [
            "Labels are rule-engine derived, not field-observed outcomes; metrics approximate the engine.",
            "Synthetic feature combinations cover documented grids, not measured farm survey data.",
        ],
        "generated_at": pd.Timestamp.utcnow().isoformat(),
    }
    (OUT_DIR / "dataset_card.json").write_text(json.dumps(card, indent=2), encoding="utf-8")
    print(f"Wrote {len(df)} rows to {path}")
    print(df["label"].value_counts().to_string())


if __name__ == "__main__":
    main()
