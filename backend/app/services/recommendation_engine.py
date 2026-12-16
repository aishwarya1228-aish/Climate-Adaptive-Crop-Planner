"""Rule-based, explainable crop suitability engine.

The scoring core is dependency-free so the ML training pipeline can import it
and derive a fully reproducible training label (see ml/build_dataset.py).
All numeric thresholds below are documented in docs/DATA_SOURCES.md.
"""
from __future__ import annotations

# Soil-test fertility class thresholds (kg/ha, indicative Indian soil-test
# rating conventions). Documented as approximations, not measured values.
NPK_THRESHOLDS = {
    "nitrogen": (280, 560),
    "phosphorus": (28, 56),
    "potash": (118, 280),
}

_WEIGHTS = {"ph": 25, "npk": 20, "temperature": 20, "rainfall": 20, "soil_type": 15}

SOIL_QUALITY_FACTOR = {
    "measured_lab": 1.0,
    "external_sourced": 0.95,
    "user_entered": 0.9,
    "estimated": 0.8,
}

DEFAULT_SOURCES = [
    "Crop requirement ranges: compiled agronomic reference table (docs/DATA_SOURCES.md); indicative, verify with local agronomist.",
    "Weather basis: Open-Meteo forecast/ERA5 archive (CC BY 4.0); observed, forecast and historical data are labelled separately.",
]


def npk_class(value: float | None, kind: str) -> str | None:
    if value is None:
        return None
    low, high = NPK_THRESHOLDS[kind]
    if value < low:
        return "low"
    if value <= high:
        return "medium"
    return "high"


_CLASS_ORDER = {"low": 0, "medium": 1, "high": 2}


def nutrient_ratio(soil_class: str | None, demand: str) -> float | None:
    """Ratio score for one nutrient: 1.0 adequate, partial if one class short."""
    if soil_class is None:
        return None
    gap = _CLASS_ORDER[demand] - _CLASS_ORDER[soil_class]
    if gap <= 0:
        return 1.0
    if gap == 1:
        return 0.5
    return 0.15


def _ratio_in_range(value: float, low: float, high: float, unit_tolerance: float) -> float:
    if low <= value <= high:
        return 1.0
    if value < low:
        return max(0.0, value / low) if low > 0 else 0.0
    return max(0.0, 1.0 - (value - high) / unit_tolerance)


def score_crop(requirement: dict, soil: dict | None, climate: dict | None) -> dict:
    """Score one crop against available soil/climate evidence.

    Returns score in 0..100 computed only over factors with available data,
    plus factor-level explanations and a confidence reflecting data completeness.
    """
    factors: list[dict] = []
    achieved = 0.0
    considered = 0.0

    soil = soil or {}
    climate = climate or {}

    # pH
    ph = soil.get("ph")
    if ph is None:
        factors.append({"factor": "Soil pH", "status": "missing", "detail": "No soil pH on record for this location."})
    else:
        ratio = _ratio_in_range(ph, requirement["ph_min"], requirement["ph_max"], unit_tolerance=1.5)
        in_range = requirement["ph_min"] <= ph <= requirement["ph_max"]
        factors.append({
            "factor": "Soil pH",
            "status": "positive" if ratio >= 0.9 else "limiting",
            "detail": (f"Recorded pH {ph} lies within the crop's optimal range "
                       f"({requirement['ph_min']}-{requirement['ph_max']}).") if in_range else
                      (f"Recorded pH {ph} lies outside the optimal range "
                       f"({requirement['ph_min']}-{requirement['ph_max']})."),
        })
        achieved += ratio * _WEIGHTS["ph"]
        considered += _WEIGHTS["ph"]

    # Nutrients N-P-K
    nutrient_specs = [
        ("nitrogen", "nitrogen_kg_ha", "n_level", "Nitrogen (N)"),
        ("phosphorus", "phosphorus_kg_ha", "p_level", "Phosphorus (P)"),
        ("potash", "potash_kg_ha", "k_level", "Potassium (K)"),
    ]
    nutrient_ratios = []
    nutrient_details = []
    for kind, soil_field, req_field, label in nutrient_specs:
        soil_class = npk_class(soil.get(soil_field), kind)
        demand = requirement[req_field]
        ratio = nutrient_ratio(soil_class, demand)
        if ratio is None:
            nutrient_details.append(f"{label}: no soil test value available.")
        else:
            nutrient_ratios.append(ratio)
            nutrient_details.append(
                f"{label}: soil class '{soil_class}' vs crop demand '{demand}'."
            )
    if nutrient_ratios:
        npk_ratio = sum(nutrient_ratios) / len(nutrient_ratios)
        achieved += npk_ratio * _WEIGHTS["npk"]
        considered += _WEIGHTS["npk"]
        factors.append({
            "factor": "Soil fertility (N-P-K)",
            "status": "positive" if npk_ratio >= 0.8 else "limiting",
            "detail": " ".join(nutrient_details),
        })
    else:
        factors.append({
            "factor": "Soil fertility (N-P-K)",
            "status": "missing",
            "detail": " ".join(nutrient_details) or "No soil nutrient data recorded.",
        })

    # Temperature
    mean_temp = climate.get("mean_temp_c")
    if mean_temp is None:
        factors.append({"factor": "Temperature", "status": "missing",
                        "detail": "Weather provider unavailable; temperature suitability not evaluated."})
    else:
        ratio = _ratio_in_range(mean_temp, requirement["temp_min_c"], requirement["temp_max_c"], unit_tolerance=10)
        factors.append({
            "factor": "Temperature",
            "status": "positive" if ratio >= 0.9 else "limiting",
            "detail": (f"Recent forecast mean temperature {mean_temp:.1f} C versus crop range "
                       f"{requirement['temp_min_c']}-{requirement['temp_max_c']} C."),
        })
        achieved += ratio * _WEIGHTS["temperature"]
        considered += _WEIGHTS["temperature"]

    # Rainfall
    rainfall = climate.get("annual_rainfall_mm")
    if rainfall is None:
        factors.append({"factor": "Rainfall", "status": "missing",
                        "detail": "Historical rainfall normals unavailable; rainfall suitability not evaluated."})
    else:
        rmin, rmax = requirement["rainfall_min_mm"], requirement["rainfall_max_mm"]
        if rainfall < rmin:
            ratio = rainfall / rmin
            status = "limiting"
            detail = (f"Location rainfall normal {rainfall} mm/year is below the crop's "
                      f"rainfed requirement of about {rmin} mm/year.")
        elif rainfall > rmax:
            ratio = 0.8  # surplus rainfall only mildly penalised (drainage dependent)
            status = "limiting"
            detail = (f"Location rainfall normal {rainfall} mm/year exceeds the typical range "
                      f"({rmin}-{rmax} mm/year); drainage measures may be needed.")
        else:
            ratio = 1.0
            status = "positive"
            detail = (f"Location rainfall normal {rainfall} mm/year is within the crop's "
                      f"typical range ({rmin}-{rmax} mm/year).")
        factors.append({"factor": "Rainfall", "status": status, "detail": detail})
        achieved += ratio * _WEIGHTS["rainfall"]
        considered += _WEIGHTS["rainfall"]

    # Soil type
    soil_type = soil.get("soil_type")
    if not soil_type:
        factors.append({"factor": "Soil type", "status": "missing",
                        "detail": "No soil texture/type recorded."})
    else:
        preferred = [s.strip().lower() for s in requirement["preferred_soils"].split(",")]
        recorded = str(soil_type).lower()
        matched = any(p and (p in recorded or recorded in p) for p in preferred)
        ratio = 1.0 if matched else 0.5
        factors.append({
            "factor": "Soil type",
            "status": "positive" if matched else "limiting",
            "detail": (f"Recorded soil type '{soil_type}' matches preferred soils "
                       f"({requirement['preferred_soils']}).") if matched else
                      (f"Recorded soil type '{soil_type}' is not among the preferred soils "
                       f"({requirement['preferred_soils']}); suitability reduced."),
        })
        achieved += ratio * _WEIGHTS["soil_type"]
        considered += _WEIGHTS["soil_type"]

    score = round(100 * achieved / considered, 1) if considered else 0.0
    if score >= 75:
        label = "Highly suitable"
    elif score >= 55:
        label = "Moderately suitable"
    elif score >= 35:
        label = "Marginally suitable"
    else:
        label = "Not recommended"

    quality = SOIL_QUALITY_FACTOR.get(soil.get("source", "user_entered"), 0.9)
    if climate.get("mean_temp_c") is not None:
        quality *= 0.97 if climate.get("data_type") == "forecast" else 1.0
    confidence = round((considered / sum(_WEIGHTS.values())) * quality, 2)

    return {
        "score": score,
        "label": label,
        "factors": factors,
        "confidence": confidence,
        "considered_weight": considered,
    }


def build_recommendations(crops: list[dict], soil: dict | None, climate: dict | None,
                          extra_sources: list[str] | None = None) -> list[dict]:
    """Rank all crops and attach alternatives + data sources."""
    ranked = []
    for crop in crops:
        scored = score_crop(crop["requirement"], soil, climate)
        ranked.append({
            "crop_id": crop["id"],
            "crop_code": crop["code"],
            "crop_name": crop["name"],
            "crop_name_ta": crop["name_ta"],
            "category": crop["category"],
            "seasons": crop["seasons"],
            "score": scored["score"],
            "label": scored["label"],
            "factors": scored["factors"],
            "alternatives": [],  # filled after ranking
            "data_sources": DEFAULT_SOURCES + (extra_sources or []),
            "confidence": scored["confidence"],
        })
    ranked.sort(key=lambda item: item["score"], reverse=True)
    names = [item["crop_name"] for item in ranked]
    for index, item in enumerate(ranked):
        item["alternatives"] = names[index + 1:index + 3]
    return ranked
