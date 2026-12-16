"""Crop calendar + forecast based sowing window advisory.

Windows come from the compiled crop calendar table; readiness status uses
Open-Meteo forecast rainfall/temperature only. Recommendations are advisory
support, never guaranteed agronomic instruction.
"""
from __future__ import annotations

from datetime import date

from app.services.weather_client import summarize_forecast

LIMITATIONS = [
    "Sowing windows are compiled crop-calendar guidance (docs/DATA_SOURCES.md), not a guarantee.",
    "Readiness assessment depends on Open-Meteo forecast availability for your location.",
    "Soil moisture at field level is not measured; treat the rainfall-onset check as indicative.",
    "Confirm final sowing decisions with the local agricultural extension office.",
]


def _month_in_window(month: int, start: int, end: int) -> bool:
    if start <= end:
        return start <= month <= end
    return month >= start or month <= end


def _next_occurrence(month: int, day: int, today: date) -> date:
    candidate = date(today.year, month, min(day, 28))
    if candidate < today:
        candidate = date(today.year + 1, month, min(day, 28))
    return candidate


def select_window(windows: list[dict], today: date) -> dict | None:
    """Choose the window covering the current month, else the next upcoming."""
    current = today.month
    covering = next((w for w in windows if _month_in_window(current, w["start_month"], w["end_month"])), None)
    if covering:
        return covering

    def months_until(w: dict) -> int:
        delta = (w["start_month"] - current) % 12
        return delta if delta else 12

    upcoming = sorted(windows, key=months_until)
    return upcoming[0] if upcoming else None


def build_advisory(crop: dict, forecast: dict | None, today: date | None = None) -> dict | None:
    """Return advisory fields for one crop, or None if calendar data absent."""
    windows = crop.get("sowing_windows") or []
    if not windows:
        return None
    today = today or date.today()
    window = select_window(windows, today)
    if window is None:
        return None

    start = _next_occurrence(window["start_month"], 10, today)
    end = _next_occurrence(window["end_month"], 20, today)
    if end < start:
        end = date(end.year + 1, end.month, end.day)

    summary = summarize_forecast(forecast) if forecast else {}
    total_precip = summary.get("total_precip_mm")
    mean_temp = summary.get("mean_temp")
    req = crop.get("requirement", {})

    reasons = [f"Calendar window: {window['label']}."]
    confidence = 0.6
    if total_precip is not None:
        reasons.append(
            f"Forecast {summary.get('forecast_days')} day rainfall total is {total_precip:.1f} mm "
            + ("(reasonable sowing support)." if total_precip >= 15 else "(low; sowing rain onset not evident).")
        )
        confidence += 0.2
    else:
        reasons.append("Forecast unavailable; readiness based on calendar only.")
    if mean_temp is not None and req:
        temp_ok = req.get("temp_min_c", 0) <= mean_temp <= req.get("temp_max_c", 60)
        reasons.append(
            f"Forecast mean temperature {mean_temp:.1f} C is "
            + ("within" if temp_ok else "outside") + " the crop's germination range."
        )
        confidence += 0.15
    if total_precip is not None and mean_temp is not None:
        ready = total_precip >= 15
        status = "favorable" if ready else "wait"
    else:
        status = "monitor"

    return {
        "crop_code": crop["code"],
        "crop_name": crop["name"],
        "crop_name_ta": crop["name_ta"],
        "window_label": window["label"],
        "recommended_start": start.isoformat(),
        "recommended_end": end.isoformat(),
        "status": status,
        "explanation": " ".join(reasons),
        "confidence": round(min(confidence, 0.95), 2),
        "limitations": LIMITATIONS,
    }
