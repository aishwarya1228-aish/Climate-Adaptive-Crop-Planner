"""Unit tests for the recommendation engine, sowing advisor and risk analyzer."""
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.services.recommendation_engine import (  # noqa: E402
    build_recommendations, npk_class, nutrient_ratio, score_crop,
)
from app.services.risk_analyzer import analyze_risks  # noqa: E402
from app.services.sowing_advisor import build_advisory, select_window  # noqa: E402

REQ = {
    "ph_min": 6.0, "ph_max": 7.0, "temp_min_c": 20, "temp_max_c": 30,
    "rainfall_min_mm": 500, "rainfall_max_mm": 900,
    "n_level": "medium", "p_level": "medium", "k_level": "medium",
    "preferred_soils": "clay,alluvial",
    "sowing_windows": [{"season": "Kharif", "start_month": 8, "end_month": 9, "label": "Kharif (Aug-Sep)"}],
    "duration_days": 100,
}


def test_npk_class_thresholds():
    assert npk_class(200, "nitrogen") == "low"
    assert npk_class(400, "nitrogen") == "medium"
    assert npk_class(700, "nitrogen") == "high"
    assert npk_class(None, "phosphorus") is None


def test_nutrient_ratio_adequate_and_deficient():
    assert nutrient_ratio("high", "medium") == 1.0
    assert nutrient_ratio("medium", "medium") == 1.0
    assert nutrient_ratio("low", "medium") == 0.5
    assert nutrient_ratio("low", "high") == 0.15
    assert nutrient_ratio(None, "high") is None


def test_score_crop_full_evidence():
    soil = {"ph": 6.5, "nitrogen_kg_ha": 400, "phosphorus_kg_ha": 40,
            "potash_kg_ha": 200, "soil_type": "clay loam", "source": "measured_lab"}
    climate = {"mean_temp_c": 26, "annual_rainfall_mm": 700, "data_type": "forecast"}
    result = score_crop(REQ, soil, climate)
    assert result["score"] > 75
    assert result["label"] == "Highly suitable"
    assert result["confidence"] > 0.85
    statuses = {f["factor"]: f["status"] for f in result["factors"]}
    assert statuses["Soil pH"] == "positive"
    assert statuses["Rainfall"] == "positive"


def test_score_crop_missing_evidence_excluded_not_assumed():
    result = score_crop(REQ, None, None)
    assert result["score"] == 0.0
    statuses = {f["factor"]: f["status"] for f in result["factors"]}
    assert all(status == "missing" for status in statuses.values())
    assert result["confidence"] < 0.5


def test_score_crop_limiting_factors():
    soil = {"ph": 8.5, "nitrogen_kg_ha": 140, "phosphorus_kg_ha": 14,
            "potash_kg_ha": 60, "soil_type": "sandy", "source": "user_entered"}
    climate = {"mean_temp_c": 36, "annual_rainfall_mm": 300, "data_type": "forecast"}
    result = score_crop(REQ, soil, climate)
    assert result["score"] < 55
    assert result["label"] in ("Marginally suitable", "Not recommended")


def test_build_recommendations_ranks_and_adds_alternatives():
    crops = [
        {"id": 1, "code": "rice", "name": "Rice", "name_ta": "நெல்", "category": "cereal",
         "seasons": "Kharif", "requirement": REQ},
        {"id": 2, "code": "pearl_millet", "name": "Pearl Millet", "name_ta": "கம்பு",
         "category": "cereal", "seasons": "Kharif",
         "requirement": {**REQ, "ph_min": 6.0, "ph_max": 8.0, "rainfall_min_mm": 350,
                          "rainfall_max_mm": 650, "temp_max_c": 35}},
    ]
    soil = {"ph": 8.0, "nitrogen_kg_ha": 300, "phosphorus_kg_ha": 30, "potash_kg_ha": 150,
            "soil_type": "sandy loam", "source": "measured_lab"}
    climate = {"mean_temp_c": 32, "annual_rainfall_mm": 450, "data_type": "forecast"}
    ranked = build_recommendations(crops, soil, climate)
    assert ranked[0]["crop_code"] == "pearl_millet"
    assert ranked[0]["score"] >= ranked[1]["score"]
    assert ranked[0]["alternatives"] == ["Rice"]
    assert ranked[0]["data_sources"]


def test_sowing_window_selection_wraps_year_end():
    windows = [
        {"season": "Rabi", "start_month": 12, "end_month": 2, "label": "Rabi (Dec-Feb)"},
        {"season": "Kharif", "start_month": 6, "end_month": 7, "label": "Kharif (Jun-Jul)"},
    ]
    chosen = select_window(windows, date(2026, 12, 5))
    assert chosen["label"].startswith("Rabi")
    chosen = select_window(windows, date(2026, 6, 15))
    assert chosen["label"].startswith("Kharif")


def test_sowing_advisory_without_forecast_is_monitor():
    crop = {"code": "rice", "name": "Rice", "name_ta": "நெல்", "sowing_windows": REQ["sowing_windows"],
            "requirement": {"temp_min_c": 20, "temp_max_c": 30}}
    advisory = build_advisory(crop, None, today=date(2026, 6, 15))
    assert advisory["status"] == "monitor"
    assert advisory["limitations"]
    assert advisory["recommended_start"] <= advisory["recommended_end"]


def test_sowing_advisory_favorable_with_rain():
    forecast = {"dates": ["2026-06-15", "2026-06-16"], "temp_max_c": [30, 31],
                "temp_min_c": [22, 23], "precip_mm": [12.0, 8.0]}
    crop = {"code": "rice", "name": "Rice", "name_ta": "நெல்", "sowing_windows": REQ["sowing_windows"],
            "requirement": {"temp_min_c": 20, "temp_max_c": 30}}
    advisory = build_advisory(crop, forecast, today=date(2026, 6, 15))
    assert advisory["status"] == "favorable"


def test_risk_analyzer_detects_heavy_rain_and_heat():
    forecast = {"dates": ["2026-05-01", "2026-05-02", "2026-05-03"],
                "temp_max_c": [39.0, 41.0, 38.0], "temp_min_c": [24, 25, 24],
                "precip_mm": [5.0, 70.0, 0.0]}
    historical = {"years": {
        "2016": {"total_precip_mm": 900, "sample_days": 365},
        "2017": {"total_precip_mm": 700, "sample_days": 365},
        "2018": {"total_precip_mm": 1500, "sample_days": 365},
        "2019": {"total_precip_mm": 400, "sample_days": 365},
    }}
    risks = analyze_risks(forecast, historical, {"temp_min_c": 20, "temp_max_c": 32})
    by_type = {r["risk_type"]: r for r in risks}
    assert by_type["excessive_rainfall"]["severity"] == "high"
    assert by_type["heat_stress"]["severity"] == "high"
    assert by_type["drought"]["severity"] == "low"
    assert by_type["temperature_stress"]["severity"] == "low"
    assert by_type["rainfall_variability"]["severity"] in ("moderate", "high")
    assert by_type["excessive_rainfall"]["data_basis"].startswith("Open-Meteo")


def test_risk_analyzer_without_data_returns_empty():
    assert analyze_risks(None, None, None) == []
