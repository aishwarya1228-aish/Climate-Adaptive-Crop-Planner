"""Advisory PDF report generation (ReportLab)."""
from __future__ import annotations

from io import BytesIO

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.enums import TA_CENTER, TA_LEFT
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

BRAND = colors.HexColor("#0B6B4F")
SAGE = colors.HexColor("#0B8457")
IVORY = colors.HexColor("#D9F2E3")

H1 = ParagraphStyle("h1", fontName="Times-Bold", fontSize=16, leading=20, alignment=TA_CENTER, textColor=BRAND, spaceAfter=6)
H2 = ParagraphStyle("h2", fontName="Times-Bold", fontSize=12, leading=16, alignment=TA_CENTER, textColor=BRAND, spaceBefore=12, spaceAfter=6)
BODY = ParagraphStyle("body", fontName="Times-Roman", fontSize=12, leading=16, alignment=TA_LEFT)
SMALL = ParagraphStyle("small", fontName="Times-Roman", fontSize=12, leading=16, alignment=TA_LEFT, textColor=colors.HexColor("#1F2A24"))


def _kv_table(rows: list[tuple[str, str]]) -> Table:
    table = Table(rows, colWidths=[45 * mm, 115 * mm])
    table.setStyle(TableStyle([
        ("GRID", (0, 0), (-1, -1), 0.4, SAGE),
        ("BACKGROUND", (0, 0), (0, -1), IVORY),
        ("FONTNAME", (0, 0), (-1, -1), "Times-Roman"),
        ("FONTSIZE", (0, 0), (-1, -1), 12),
        ("ALIGN", (0, 0), (-1, -1), "LEFT"),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("TOPPADDING", (0, 0), (-1, -1), 3),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
    ]))
    return table


def _page_border(canvas, doc) -> None:
    """Border line on all four sides of every page."""
    canvas.saveState()
    canvas.setStrokeColor(BRAND)
    canvas.setLineWidth(1.5)
    canvas.rect(36, 36, A4[0] - 72, A4[1] - 72, stroke=1, fill=0)
    canvas.restoreState()


def build_advisory_pdf(report: dict) -> bytes:
    """report: structured dict assembled by the reports endpoint."""
    buffer = BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4, title=f"Advisory Report - {report.get('farmer_name', '')}")
    story = [
        Paragraph("AGROCLIMATE INTELLIGENCE", H1),
        Paragraph("CLIMATE-ADAPTIVE CROP PLANNING AND SOWING ADVISORY REPORT", H2),
        Spacer(1, 6),
    ]

    story.append(Paragraph("1. FARMER AND LOCATION", H2))
    story.append(_kv_table([
        ("Farmer", str(report.get("farmer_name", "-"))),
        ("District", f"{report.get('district_name', '-')} ({report.get('district_name_ta', '-')})"),
        ("Village", str(report.get("village") or "-")),
        ("Coordinates", f"{report.get('latitude')}, {report.get('longitude')}"),
    ]))

    story.append(Paragraph("2. WEATHER SUMMARY", H2))
    weather = report.get("weather") or {}
    if weather:
        story.append(_kv_table([
            ("Condition", str(weather.get("condition", "-"))),
            ("Temperature", f"{weather.get('temperature_c')} C (observed)" if weather.get("temperature_c") is not None else "unavailable"),
            ("Humidity", f"{weather.get('humidity_pct')} %" if weather.get("humidity_pct") is not None else "unavailable"),
            ("Precipitation", f"{weather.get('precipitation_mm')} mm" if weather.get("precipitation_mm") is not None else "unavailable"),
            ("Wind speed", f"{weather.get('wind_speed_kmh')} km/h" if weather.get("wind_speed_kmh") is not None else "unavailable"),
            ("Source", str(weather.get("source", "-"))),
        ]))
    else:
        story.append(Paragraph("Weather provider unavailable at generation time; weather section omitted.", BODY))

    story.append(Paragraph("3. SOIL INFORMATION", H2))
    soil = report.get("soil") or {}
    if soil:
        story.append(_kv_table([
            ("Soil type", str(soil.get("soil_type", "-"))),
            ("pH", "-" if soil.get("ph") is None else str(soil["ph"])),
            ("Nitrogen", "-" if soil.get("nitrogen_kg_ha") is None else f"{soil['nitrogen_kg_ha']} kg/ha"),
            ("Phosphorus", "-" if soil.get("phosphorus_kg_ha") is None else f"{soil['phosphorus_kg_ha']} kg/ha"),
            ("Potash", "-" if soil.get("potash_kg_ha") is None else f"{soil['potash_kg_ha']} kg/ha"),
            ("Organic carbon", "-" if soil.get("organic_carbon_pct") is None else f"{soil['organic_carbon_pct']} %"),
            ("Data provenance", str(soil.get("source", "-"))),
        ]))
    else:
        story.append(Paragraph("No soil record on file; soil-dependent suitability factors were skipped.", BODY))

    story.append(Paragraph("4. RECOMMENDED CROPS", H2))
    rec_rows = [("Crop", "Score", "Suitability")]
    for rec in (report.get("recommendations") or [])[:6]:
        rec_rows.append((str(rec.get("crop_name", "-")), str(rec.get("score", "-")), str(rec.get("label", "-"))))
    story.append(_kv_table(rec_rows))

    if report.get("recommendations"):
        top = report["recommendations"][0]
        story.append(Paragraph("EXPLANATION FOR THE TOP RECOMMENDATION", H2))
        for factor in top.get("factors", []):
            story.append(Paragraph(f"- {factor.get('factor')}: {factor.get('detail')}", BODY))

    story.append(Paragraph("5. SOWING WINDOW", H2))
    sowing = report.get("sowing") or {}
    if sowing:
        story.append(_kv_table([
            ("Crop", str(sowing.get("crop_name", "-"))),
            ("Window", str(sowing.get("window_label", "-"))),
            ("Recommended dates", f"{sowing.get('recommended_start')} to {sowing.get('recommended_end')}"),
            ("Readiness", str(sowing.get("status", "-"))),
            ("Explanation", str(sowing.get("explanation", "-"))),
        ]))
    else:
        story.append(Paragraph("Sowing advisory unavailable for this combination.", BODY))

    story.append(Paragraph("6. CLIMATE RISKS", H2))
    if report.get("risks"):
        for risk in report["risks"]:
            story.append(Paragraph(
                f"- {risk.get('risk_type').replace('_', ' ').title()} ({risk.get('severity')}): {risk.get('detail')}",
                BODY))
    else:
        story.append(Paragraph("No risk assessment data available for this run.", BODY))

    story.append(Paragraph("7. DATA SOURCES", H2))
    for source in report.get("sources", []):
        story.append(Paragraph(f"- {source}", BODY))

    story.append(Paragraph("8. REPORT METADATA", H2))
    story.append(_kv_table([
        ("Generated at (UTC)", str(report.get("generated_at", "-"))),
        ("Report ID", str(report.get("report_id", "-"))),
    ]))

    story.append(Spacer(1, 8))
    story.append(Paragraph(
        "IMPORTANT LIMITATIONS: This report is decision support generated from public weather data, "
        "user-managed soil records and compiled agronomic reference ranges. It is not a substitute for "
        "professional agronomic advice or a soil-testing laboratory report. Forecast data carries inherent "
        "uncertainty; treat all recommendations as indicative and confirm locally.", SMALL))

    doc.build(story, onFirstPage=_page_border, onLaterPages=_page_border)
    return buffer.getvalue()
