"""ML artifact loading, prediction and model-version registry sync."""
from __future__ import annotations

import json
import logging
from pathlib import Path

import joblib
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.models import MLModelVersion

logger = logging.getLogger("agroclimate.ml")


class ModelUnavailable(Exception):
    pass


def artifacts_dir() -> Path:
    return Path(settings.ML_ARTIFACTS_DIR)


class MLRuntime:
    def __init__(self) -> None:
        self._loaded_version: str | None = None
        self._model = None
        self._meta: dict | None = None

    def _load(self) -> None:
        directory = artifacts_dir()
        model_path = directory / "model.joblib"
        meta_path = directory / "metadata.json"
        if not model_path.exists() or not meta_path.exists():
            raise ModelUnavailable(
                "No trained model artifacts found. Run: python ml/train.py"
            )
        version = meta_path.stat().st_mtime
        if self._model is None or self._loaded_version != self._meta.get("version"):
            self._model = joblib.load(model_path)
            with open(meta_path, encoding="utf-8") as fh:
                self._meta = json.load(fh)
            self._loaded_version = self._meta.get("version")

    def metadata(self) -> dict:
        self._load()
        return self._meta or {}

    def predict(self, features: dict) -> dict:
        """Vectorize features in metadata order and predict the crop class."""
        self._load()
        meta = self._meta
        names = meta["feature_names"]
        vector = []
        for name in names:
            if name.startswith("season_"):
                vector.append(1 if features.get("season") == name[len("season_"):].title() else 0)
            elif name.startswith("soil_class_"):
                vector.append(1 if features.get("soil_texture_class") == name[len("soil_class_"):] else 0)
            else:
                vector.append(float(features[name]))
        proba = self._model.predict_proba([vector])[0]
        classes = list(self._model.classes_)
        ranked = sorted(zip(classes, proba), key=lambda pair: pair[1], reverse=True)
        top = ranked[0]
        importances = meta.get("feature_importances", [])
        return {
            "predicted_crop": str(top[0]),
            "probability": round(float(top[1]), 4),
            "top_classes": [{"crop": c, "probability": round(float(p), 4)} for c, p in ranked[:5]],
            "model_version": meta.get("version"),
            "feature_importances": importances,
            "feature_values": dict(zip(names, vector)),
        }


runtime = MLRuntime()


def sync_model_versions(db: Session) -> MLModelVersion | None:
    """Register artifacts metadata as an MLModelVersion row (idempotent)."""
    try:
        meta = runtime.metadata()
    except (ModelUnavailable, OSError, json.JSONDecodeError):
        return None
    version = meta.get("version")
    if not version:
        return None
    existing = db.scalar(select(MLModelVersion).where(MLModelVersion.version == version))
    if existing:
        existing.is_active = True
        existing.metrics = meta.get("metrics", {})
        existing.dataset_rows = meta.get("dataset_rows", 0)
    else:
        row = MLModelVersion(
            version=version,
            algorithm=meta.get("algorithm", "unknown"),
            artifact_path=str(artifacts_dir() / "model.joblib"),
            metrics=meta.get("metrics", {}),
            dataset_rows=meta.get("dataset_rows", 0),
            is_active=True,
            notes=meta.get("notes"),
        )
        db.add(row)
    db.commit()
    return db.scalar(select(MLModelVersion).where(MLModelVersion.version == version))
