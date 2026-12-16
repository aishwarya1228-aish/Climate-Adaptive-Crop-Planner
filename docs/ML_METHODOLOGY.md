# ML Methodology

## Problem formulation

Task: multi-class crop recommendation. Given soil features (pH, N/P/K kg/ha, texture
class), climate features (mean temperature, annual rainfall) and the agronomic season,
predict the most suitable crop for the parcel.

## Label provenance (honest statement)

The training label is **the crop with the highest suitability score from the
documented rule engine** (`backend/app/services/recommendation_engine.py`), evaluated
on systematically sampled feature combinations built from the same documented
reference tables (crop requirement ranges, soil fertility class conventions, common
Tamil Nadu texture classes, season enumerations — see `docs/DATA_SOURCES.md`).

Consequences stated plainly:

- Reported metrics measure how accurately the model approximates the documented
  engine on held-out combinations. They are **not** agronomic validation accuracy
  against field outcomes.
- No fabricated ground truth, field-trial claims or invented accuracy numbers appear
  anywhere in this repository or its UI.
- The dataset card (`datasets/dataset_card.json`) records this provenance and the
  feature sources for reproducibility.

## Dataset construction (`ml/build_dataset.py`)

- Feature grids: pH ∈ {4.8 … 8.5}, N ∈ {140 … 700}, P ∈ {14 … 70}, K ∈ {60 … 420}
  kg/ha (aligned to documented soil-test class thresholds), 8 texture classes,
  temperatures 18–36 °C, rainfall 300–1800 mm, seasons Kharif/Rabi/Summer.
- 12,000 sampled combinations (seeded shuffle) × rule-engine argmax label over the
  18-crop catalogue; the label-side record also stores the winning suitability score
  for auditability.
- Output: `datasets/crop_suitability_dataset.csv` + `datasets/dataset_card.json`.

## Preprocessing and feature engineering

- Numeric features passed through as-is; one-hot encoding for texture class and
  season (columns `soil_class_*`, `season_*`); logistic regression adds standard
  scaling inside its pipeline.
- Cleaning: dropna and duplicate removal executed and reported before splitting.

## Splitting and leakage control

- Single stratification-relevant random permutation (seed 42) split into
  train 60% / validation 20% / test 20%. Each row is an independent synthetic
  combination, so row-level splitting introduces no leakage between rows; no
  target-derived feature is used, and no test information informs preprocessing
  (one-hot categories and scaling are fit on the training partition for the selected
  linear model).

## Models compared

1. Logistic Regression (multinomial, max_iter 3000, scaled pipeline)
2. Random Forest (200 trees, seeded)
3. Extra Trees (200 trees, seeded)

Selection criterion: highest validation macro-F1 (guards class imbalance better than
accuracy). The chosen model is then evaluated exactly once on the held-out test set.

## Metrics reported

Accuracy, macro precision, macro recall, macro F1 (validation and test), full
per-class classification report, and a confusion matrix — all persisted to
`ml/artifacts/evaluation_report.json`; headline test metrics are embedded in
`ml/artifacts/metadata.json` and surfaced in the admin console.

## Versioning, persistence and serving

- Artifacts: `ml/artifacts/model.joblib` (Joblib), `metadata.json` (version stamp,
  algorithm, feature order, class list, metrics, dataset rows, split sizes, feature
  importances, provenance notes), `evaluation_report.json`.
- Versioning: timestamp-based version strings; the backend registers each trained
  version into `ml_model_versions` (metrics snapshot, active flag) and prediction
  records reference their producing model version.
- Serving: `POST /api/v1/predictions` vectorizes the request in metadata feature
  order, predicts with probabilities, returns the top class, top-5 distribution and
  feature importances, and stores an auditable prediction row. When artifacts are
  absent the endpoint returns 503 with the exact training command — never a fallback
  fabricated prediction.

## Interpretation guidance

- Feature importances (tree models) explain which inputs drive the approximation of
  the rule engine; they are not causal agronomy findings.
- Because labels derive from ranges in the reference tables, predictions inherit the
  documented limitations of those ranges; treat outputs as decision support and pair
  them with the rule-engine explanations shown in the recommendation UI.

## Reproducibility

```bash
python ml/build_dataset.py   # rebuild dataset + card (seeded)
python ml/train.py           # retrain, re-evaluate, rewrite artifacts
```
CI re-executes both steps and uploads the artifacts for inspection.
