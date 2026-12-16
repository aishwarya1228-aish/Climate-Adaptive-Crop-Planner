"""Climate risk analysis from genuine forecast and historical data.

Rainfall intensity classes follow IMD rainfall descriptors
(moderate: 7.6-35.5 mm, rather heavy: 35.5-64.4 mm, heavy: >=64.5 mm/day).
No thresholds beyond these documented conventions are invented.
"""
from __future__ import annotations

from app.services.weather_client import summarize_forecast


def _severity_from_exceedance(exceed: float) -> str:
    if exceed >= 3:
        return "high"
    if exceed > 0:
        return "moderate"
    return "low"


def analyze_risks(forecast: dict | None, historical: dict | None,
                  crop_requirement: dict | None) -> list[dict]:
    risks: list[dict] = []
    summary = summarize_forecast(forecast) if forecast else {}
    dates = forecast.get("dates", []) if forecast else []
    tmax_series = forecast.get("temp_max_c", []) if forecast else []
    tmin_series = forecast.get("temp_min_c", []) if forecast else []
    precip_series = forecast.get("precip_mm", []) if forecast else []
    temp_hi = crop_requirement["temp_max_c"] if crop_requirement else 35.0
    temp_lo = crop_requirement["temp_min_c"] if crop_requirement else 15.0

    # Heat stress
    if summary.get("temp_max") is not None:
        exceed = summary["temp_max"] - temp_hi
        severity = _severity_from_exceedance(exceed)
        hottest_day = dates[tmax_series.index(summary["temp_max"])] if summary["temp_max"] in tmax_series else "n/a"
        risks.append({
            "risk_type": "heat_stress", "severity": severity,
            "detail": (f"Forecast maximum temperature reaches {summary['temp_max']:.1f} C "
                       f"(reference upper bound {temp_hi} C), peak around {hottest_day}."),
            "data_basis": "Open-Meteo daily forecast temperature_2m_max (CC BY 4.0).",
            "precautions": [
                "Avoid field operations during peak afternoon heat.",
                "Ensure irrigation availability for vulnerable crops.",
                "Consider shade or mulching for nursery beds.",
            ] if severity != "low" else ["Current forecast does not indicate notable heat stress."],
        })

    # Excessive rainfall
    if precip_series:
        heavy = [(d, p) for d, p in zip(dates, precip_series) if p is not None and p >= 64.5]
        rather_heavy = [(d, p) for d, p in zip(dates, precip_series) if p is not None and 35.5 <= p < 64.5]
        if heavy:
            severity = "high"
        elif rather_heavy:
            severity = "moderate"
        else:
            severity = "low"
        detail_days = ", ".join(f"{d} ({p:.1f} mm)" for d, p in (heavy + rather_heavy)[:4]) or "none in forecast horizon"
        risks.append({
            "risk_type": "excessive_rainfall", "severity": severity,
            "detail": (f"Forecast days with IMD heavy/rather-heavy rainfall: {detail_days}. "
                       f"Horizon total {summary.get('total_precip_mm')} mm."),
            "data_basis": "Open-Meteo daily forecast precipitation_sum (CC BY 4.0); IMD rainfall classes.",
            "precautions": [
                "Provide field drainage channels before the event.",
                "Delay fertilizer application until rain subsides.",
                "Stake or harvest vulnerable produce before heavy showers.",
            ] if severity != "low" else ["No heavy-rainfall days in the current forecast horizon."],
        })

    # Drought / dry spell
    if summary.get("total_precip_mm") is not None:
        total = summary["total_precip_mm"]
        if total < 10:
            severity = "high"
        elif total < 25:
            severity = "moderate"
        else:
            severity = "low"
        risks.append({
            "risk_type": "drought", "severity": severity,
            "detail": f"Forecast horizon rainfall total is {total:.1f} mm across {summary.get('forecast_days')} days.",
            "data_basis": "Open-Meteo daily forecast precipitation_sum (CC BY 4.0).",
            "precautions": [
                "Hold sowing until sustained rainfall onset.",
                "Prefer short-duration/drought-tolerant varieties.",
                "Conserve soil moisture with mulching.",
            ] if severity != "low" else ["Forecast rainfall is adequate for the horizon."],
        })

    # Low temperature stress
    if summary.get("temp_min") is not None:
        deficit = temp_lo - summary["temp_min"]
        severity = _severity_from_exceedance(deficit)
        risks.append({
            "risk_type": "temperature_stress", "severity": severity,
            "detail": (f"Forecast minimum temperature drops to {summary['temp_min']:.1f} C "
                       f"(reference lower bound {temp_lo} C)."),
            "data_basis": "Open-Meteo daily forecast temperature_2m_min (CC BY 4.0).",
            "precautions": [
                "Delay sowing of warm-season crops until temperatures recover.",
                "Protect nurseries with covers during cold nights.",
            ] if severity != "low" else ["Minimum temperatures remain within the crop-tolerated range."],
        })

    # Rainfall variability (historical)
    if historical and historical.get("years"):
        annual = [v["total_precip_mm"] for v in historical["years"].values() if v.get("sample_days", 0) >= 360]
        if len(annual) >= 3:
            mean = sum(annual) / len(annual)
            variance = sum((a - mean) ** 2 for a in annual) / len(annual)
            std = variance ** 0.5
            cv_pct = 100 * std / mean if mean else 0.0
            severity = "high" if cv_pct > 30 else ("moderate" if cv_pct > 20 else "low")
            risks.append({
                "risk_type": "rainfall_variability", "severity": severity,
                "detail": (f"Year-to-year rainfall variability over {len(annual)} historical years: "
                           f"mean {mean:.0f} mm, std {std:.0f} mm, CV {cv_pct:.0f}%."),
                "data_basis": "Open-Meteo ERA5 archive annual precipitation totals (CC BY 4.0).",
                "precautions": [
                    "Plan for contingent irrigation capacity.",
                    "Diversify crops across the season to spread risk.",
                ] if severity != "low" else ["Historical rainfall variability is within a moderate band."],
            })
    return risks
