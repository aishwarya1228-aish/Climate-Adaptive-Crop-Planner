// Demo-mode API used only when VITE_DEMO_MODE=true (GitHub Pages build).
// It serves clearly-labelled sample data in the browser so the deployed demo
// is usable without a backend. Weather is fetched live from Open-Meteo
// (CC BY 4.0) when possible, with a sample fallback. Nothing here writes to
// a server; edits live only in memory for the session.
import { DEMO_CROPS, DEMO_DISTRICTS } from "./demoData.js";

export const DEMO_MODE = import.meta.env.VITE_DEMO_MODE === "true";

const karur = DEMO_DISTRICTS.find((d) => d.name === "Karur") || DEMO_DISTRICTS[0];

let profile = {
  district_id: karur.id, village: "Demo village", farm_size_acres: 2.5,
  latitude: karur.latitude, longitude: karur.longitude,
};

let soilRecords = [
  {
    id: 1, district_id: karur.id, soil_type: "red loam", source: "measured_lab",
    ph: 6.8, nitrogen_kg_ha: 320, phosphorus_kg_ha: 28, potash_kg_ha: 210,
    organic_carbon_pct: 0.62, soil_moisture_pct: 24, notes: "Demo sample record",
    recorded_at: new Date().toISOString(),
  },
  {
    id: 2, district_id: karur.id, soil_type: "clay loam", source: "user_entered",
    ph: 7.1, nitrogen_kg_ha: 260, phosphorus_kg_ha: 22, potash_kg_ha: 180,
    organic_carbon_pct: 0.48, soil_moisture_pct: 31, notes: "Demo sample record",
    recorded_at: new Date(Date.now() - 86400000 * 30).toISOString(),
  },
];

let notifications = [
  {
    id: 1, kind: "climate_alert", is_read: false,
    title: "Demo: heavy rainfall watch",
    body: "Sample advisory — in the full system this alert is generated from forecast risk analysis.",
    created_at: new Date().toISOString(),
  },
  {
    id: 2, kind: "system", is_read: true,
    title: "Welcome to the demo",
    body: "You are viewing sample data. Connect the FastAPI backend for live records.",
    created_at: new Date(Date.now() - 86400000).toISOString(),
  },
];

let reports = [];
let nextId = 100;

const districtById = (id) => DEMO_DISTRICTS.find((d) => d.id === Number(id)) || karur;
const cropById = (id) => DEMO_CROPS.find((c) => c.id === Number(id));

function parse(path) {
  const [pathname, query = ""] = path.split("?");
  return { pathname, params: new URLSearchParams(query) };
}

const WEATHER_CODES = [
  [0, "Clear sky"], [1, "Mainly clear"], [2, "Partly cloudy"], [3, "Overcast"],
  [45, "Fog"], [48, "Fog"], [51, "Light drizzle"], [53, "Drizzle"], [55, "Drizzle"],
  [61, "Light rain"], [63, "Rain"], [65, "Heavy rain"], [80, "Rain showers"],
  [81, "Rain showers"], [82, "Violent rain showers"], [95, "Thunderstorm"],
];
const conditionFor = (code) =>
  (WEATHER_CODES.find(([c]) => c === code) || [null, "Variable"])[1];

async function openMeteo(district) {
  const url = "https://api.open-meteo.com/v1/forecast" +
    `?latitude=${district.latitude}&longitude=${district.longitude}` +
    "&current=temperature_2m,relative_humidity_2m,precipitation,weather_code,wind_speed_10m" +
    "&daily=temperature_2m_max,temperature_2m_min,precipitation_sum" +
    "&forecast_days=7&timezone=Asia%2FKolkata";
  const response = await fetch(url);
  if (!response.ok) throw new Error("Open-Meteo unavailable");
  return response.json();
}

function sampleWeather(district) {
  const dates = Array.from({ length: 7 }, (_, i) =>
    new Date(Date.now() + i * 86400000).toISOString().slice(0, 10));
  return {
    current: {
      condition: "Partly cloudy (sample)", temperature_c: 31.4, humidity_pct: 58,
      precipitation_mm: 0, wind_speed_kmh: 11.2,
      observed_at: new Date().toISOString().slice(0, 16), cached: false, district: district.name,
    },
    forecast: {
      dates, temp_max_c: [32, 33, 31, 30, 32, 33, 32],
      temp_min_c: [23, 23, 22, 22, 23, 24, 23],
      precip_mm: [0, 2.1, 8.4, 1.2, 0, 0, 3.6], district: district.name,
    },
  };
}

async function weather(district) {
  try {
    const data = await openMeteo(district);
    return {
      current: {
        condition: conditionFor(data.current.weather_code),
        temperature_c: data.current.temperature_2m,
        humidity_pct: data.current.relative_humidity_2m,
        precipitation_mm: data.current.precipitation,
        wind_speed_kmh: data.current.wind_speed_10m,
        observed_at: data.current.time, cached: false, district: district.name,
      },
      forecast: {
        dates: data.daily.time, temp_max_c: data.daily.temperature_2m_max,
        temp_min_c: data.daily.temperature_2m_min,
        precip_mm: data.daily.precipitation_sum, district: district.name,
      },
    };
  } catch {
    return sampleWeather(district);
  }
}

// Simplified, transparent scoring for the demo, mirroring the documented
// rule-engine idea: reward crops whose pH/temperature/rainfall ranges and
// preferred soils match the demo soil record and district.
function scoreCrop(crop, district, soil) {
  const req = crop.requirement || {};
  let score = 45;
  const factors = [];
  const ph = soil?.ph ?? 6.8;
  if (ph >= (req.ph_min ?? 0) && ph <= (req.ph_max ?? 14)) {
    score += 18;
    factors.push({ factor: "Soil pH", status: "positive", detail: `pH ${ph} is inside the ${req.ph_min}–${req.ph_max} range for ${crop.name}.` });
  } else {
    score -= 10;
    factors.push({ factor: "Soil pH", status: "limiting", detail: `pH ${ph} is outside the ${req.ph_min}–${req.ph_max} range for ${crop.name}.` });
  }
  const soils = (req.preferred_soils || "").split(",").map((s) => s.trim());
  if (soil && soils.includes(soil.soil_type)) {
    score += 14;
    factors.push({ factor: "Soil type", status: "positive", detail: `${soil.soil_type} is a preferred soil for ${crop.name}.` });
  } else {
    factors.push({ factor: "Soil type", status: "missing", detail: `Preferred soils: ${req.preferred_soils || "not documented"}.` });
  }
  const rainMid = ((req.rainfall_min_mm ?? 600) + (req.rainfall_max_mm ?? 1200)) / 2;
  const districtRain = 650 + ((district.latitude * 37) % 500);
  const rainFit = Math.max(0, 16 - Math.abs(districtRain - rainMid) / 60);
  score += rainFit;
  factors.push({
    factor: "Rainfall", status: rainFit > 9 ? "positive" : "limiting",
    detail: `Demo district rainfall basis ≈ ${Math.round(districtRain)} mm vs crop range ${req.rainfall_min_mm}–${req.rainfall_max_mm} mm.`,
  });
  score = Math.max(5, Math.min(97, Math.round(score)));
  return { score, factors };
}

function recommendations(district, limit) {
  const soil = soilRecords[0];
  const scored = DEMO_CROPS.map((crop) => {
    const { score, factors } = scoreCrop(crop, district, soil);
    return {
      crop_id: crop.id, crop_code: crop.code, crop_name: crop.name,
      crop_name_ta: crop.name_ta, category: crop.category, seasons: crop.seasons,
      score, label: score >= 75 ? "Highly suitable" : score >= 55 ? "Suitable" : "Marginal",
      factors, alternatives: [], confidence: 0.72,
      data_sources: ["Demo sample soil record", "Crop requirement knowledge base (seed data)", "Demo district rainfall basis"],
    };
  }).sort((a, b) => b.score - a.score);
  scored.forEach((rec, i) => {
    rec.alternatives = scored.slice(i + 1, i + 3).map((r) => r.crop_name);
  });
  return {
    district: district.name, generated_at: new Date().toISOString(),
    soil_available: true, soil_source: soil.source, weather_available: true,
    rainfall_basis: "demo sample basis",
    recommendations: scored.slice(0, limit),
    limitations: [
      "Demo mode: scores use sample soil data and a simplified client-side scoring port.",
      "The full system uses the FastAPI rule engine with live weather and farmer soil records.",
    ],
  };
}

function sowing(district, cropId) {
  const today = new Date();
  const crops = cropId ? [cropById(cropId)].filter(Boolean) : DEMO_CROPS.slice(0, 8);
  return crops.map((crop) => {
    const windows = crop.requirement?.sowing_windows || [];
    let best = null;
    for (const w of windows) {
      for (const yearOffset of [0, 1]) {
        const start = new Date(today.getFullYear() + yearOffset, w.start_month - 1, 1);
        const end = new Date(today.getFullYear() + yearOffset, w.end_month, 0);
        if (end >= today && (!best || start < best.start)) best = { w, start, end };
      }
    }
    if (!best) best = { w: { label: "Next season" }, start: today, end: new Date(Date.now() + 30 * 86400000) };
    const days = Math.round((best.start - today) / 86400000);
    const status = days <= 0 ? "favorable" : days <= 45 ? "monitor" : "wait";
    return {
      crop_code: crop.code, crop_name: crop.name, crop_name_ta: crop.name_ta,
      window_label: best.w.label,
      recommended_start: best.start.toISOString().slice(0, 10),
      recommended_end: best.end.toISOString().slice(0, 10),
      status, confidence: 0.7,
      explanation: `Demo advisory for ${district.name}: ${crop.name} sowing window "${best.w.label}" ` +
        (days <= 0 ? "is open now." : `opens in about ${days} days.`) +
        " Confirm soil moisture and the live forecast before sowing.",
      limitations: ["Demo mode sample advisory; full system combines crop calendar with forecast readiness."],
    };
  });
}

function risks(district) {
  return [
    {
      risk_type: "dry_spell", severity: "moderate",
      detail: `Demo: erratic monsoon breaks can delay sowing in ${district.name}; keep a contingency crop ready.`,
      data_basis: "Demo sample (full system: forecast + ERA5 variability)",
      precautions: ["Stagger sowing dates", "Mulch to retain soil moisture", "Prefer short-duration varieties if onset is late"],
    },
    {
      risk_type: "heavy_rainfall", severity: "low",
      detail: "Demo: intense rain bursts may waterlog low-lying plots.",
      data_basis: "Demo sample (full system: IMD rainfall classes on forecast)",
      precautions: ["Ensure field drainage", "Avoid sowing immediately before a forecast heavy-rain day"],
    },
    {
      risk_type: "heat_stress", severity: "moderate",
      detail: "Demo: high daytime temperatures can stress seedlings after germination.",
      data_basis: "Demo sample (full system: forecast temperature thresholds)",
      precautions: ["Sow in the cooler part of the window", "Light irrigation at germination if available"],
    },
  ];
}

function historical(district, params) {
  const from = Number(params.get("from_year")) || 2019;
  const to = Number(params.get("to_year")) || 2025;
  const months = [];
  const years = [];
  const seed = district.latitude * 100 + district.longitude;
  for (let year = from; year <= to; year += 1) {
    let yearRain = 0;
    for (let month = 1; month <= 12; month += 1) {
      const monsoon = [6, 7, 8, 9, 10, 11].includes(month) ? 1 : 0.25;
      const rain = Math.round((40 + ((seed * (month + 3) * (year % 7 + 2)) % 160)) * monsoon);
      yearRain += rain;
      months.push({
        year, month, total_precip_mm: rain,
        avg_temp_c: Math.round((26 + 4 * Math.sin((month - 3) / 12 * Math.PI * 2)) * 10) / 10,
      });
    }
    years.push({ year, total_precip_mm: yearRain });
  }
  return {
    district: district.name, months, years,
    seasonal: {
      southwest_monsoon: { mean_monthly_precip_mm: 118, mean_temp_c: 29.4 },
      northeast_monsoon: { mean_monthly_precip_mm: 132, mean_temp_c: 27.1 },
      winter: { mean_monthly_precip_mm: 18, mean_temp_c: 25.2 },
      summer: { mean_monthly_precip_mm: 34, mean_temp_c: 31.8 },
    },
    coverage: { months_stored: months.length, start: `${from}-01`, end: `${to}-12` },
    source: "Demo sample series (full system: ERA5 via Open-Meteo archive, CC BY 4.0)",
    limitations: ["Demo mode generates an illustrative series; it is not measured climate data."],
  };
}

function prediction(body) {
  const district = districtById(body?.district_id);
  const recs = recommendations(district, 5).recommendations;
  const total = recs.reduce((sum, r) => sum + r.score, 0) || 1;
  const top = recs.map((r) => ({ crop: r.crop_name, probability: Math.round((r.score / total) * 1000) / 1000 }));
  return {
    predicted_crop: top[0]?.crop || "Rice (Paddy)",
    probability: top[0]?.probability || 0.4,
    top_classes: top,
    model_version: "demo (no backend model)",
    feature_importances: [
      { feature: "annual_rainfall_mm", importance: 0.31 },
      { feature: "soil_ph", importance: 0.24 },
      { feature: "mean_temp_c", importance: 0.19 },
      { feature: "nitrogen_kg_ha", importance: 0.14 },
      { feature: "season", importance: 0.12 },
    ],
    explanation: "Demo mode: this ranking comes from the simplified client-side scoring, " +
      "not the trained ML model. In the full system a RandomForest classifier trained on " +
      "rule-engine-labelled data serves this prediction with stored explanations.",
  };
}

export async function demoApiFetch(path, options = {}) {
  const { pathname, params } = parse(path);
  const method = (options.method || "GET").toUpperCase();
  const body = typeof options.body === "string" ? JSON.parse(options.body || "{}") : options.body;
  const district = districtById(params.get("district_id") || profile.district_id);

  if (pathname === "/users/me") {
    return { id: 1, email: "demo.farmer@example.com", full_name: "Demo Farmer", role: "farmer" };
  }
  if (pathname === "/users/me/profile") {
    if (method === "PUT") { profile = { ...profile, ...body }; }
    return profile;
  }
  if (pathname === "/users/me/password") return { detail: "Demo mode: password unchanged" };
  if (pathname.startsWith("/auth/")) {
    return { access_token: "demo", refresh_token: "demo", token_type: "bearer" };
  }
  if (pathname === "/districts") {
    const q = (params.get("q") || "").toLowerCase();
    return DEMO_DISTRICTS.filter((d) => d.name.toLowerCase().includes(q));
  }
  if (pathname === "/crops") return DEMO_CROPS;
  if (pathname === "/weather/current") return (await weather(district)).current;
  if (pathname === "/weather/forecast") return (await weather(district)).forecast;
  if (pathname === "/soil/records/latest") return soilRecords[0] || null;
  if (pathname === "/soil/records") {
    if (method === "POST") {
      const record = { id: nextId++, recorded_at: new Date().toISOString(), ...body };
      soilRecords = [record, ...soilRecords];
      return record;
    }
    return soilRecords;
  }
  if (pathname.startsWith("/soil/records/") && method === "DELETE") {
    const id = Number(pathname.split("/").pop());
    soilRecords = soilRecords.filter((r) => r.id !== id);
    return null;
  }
  if (pathname === "/recommendations") {
    return recommendations(district, Number(params.get("limit")) || 10);
  }
  if (pathname === "/predictions" && method === "POST") return prediction(body);
  if (pathname === "/sowing") return sowing(district, params.get("crop_id"));
  if (pathname === "/risks") return risks(district);
  if (pathname === "/historical") return historical(district, params);
  if (pathname === "/notifications/unread-count") {
    return { unread: notifications.filter((n) => !n.is_read).length };
  }
  if (pathname === "/notifications") return notifications;
  if (/^\/notifications\/\d+\/read$/.test(pathname)) {
    const id = Number(pathname.split("/")[2]);
    notifications = notifications.map((n) => (n.id === id ? { ...n, is_read: true } : n));
    return { detail: "read" };
  }
  if (pathname === "/reports/advisory") {
    const report = {
      id: nextId++, generated_at: new Date().toISOString(),
      summary: `Demo advisory report for ${district.name} (sample data)`,
    };
    reports = [report, ...reports];
    return new Response(demoReportPdf(district), {
      headers: { "Content-Type": "application/pdf" },
    });
  }
  if (pathname === "/reports") return { total: reports.length, items: reports };
  if (pathname.startsWith("/reports/")) {
    return new Blob([demoReportPdf(district)], { type: "application/pdf" });
  }
  throw new Error(`Demo mode: no sample data for ${pathname}`);
}

// Formal report layout requested for the in-app advisory PDF:
// Times New Roman (PDF core Times-Roman/Times-Bold), body text 12 pt,
// title and headings centred, bold, in CAPITAL letters; contents
// left-aligned point by point; and
// a border line on all four sides of the A4 page.
function demoReportLines(district) {
  const recs = recommendations(district, 4).recommendations;
  return [
    { text: "AGROCLIMATE INTELLIGENCE", kind: "title" },
    { text: "DEMO ADVISORY REPORT", kind: "heading" },
    { text: "", kind: "body" },
    { text: "DISTRICT DETAILS", kind: "heading" },
    { text: `- District: ${district.name}`, kind: "body" },
    { text: "- This is a demo report generated in the browser from sample data.", kind: "body" },
    { text: "- The full system generates this report via the FastAPI backend.", kind: "body" },
    { text: "", kind: "body" },
    { text: "TOP DEMO CROP RECOMMENDATIONS", kind: "heading" },
    ...recs.map((r, i) => ({
      text: `${i + 1}. ${r.crop_name} - ${r.score}/100 (${r.label})`,
      kind: "body",
    })),
    { text: "", kind: "body" },
    { text: "NOTE", kind: "heading" },
    { text: "- Sample data for demonstration only.", kind: "body" },
    { text: "- Confirm locally before sowing.", kind: "body" },
  ];
}

// Approximate Times character widths (units per em) so each line can be
// centred on the page without embedding a font.
function timesWidth(text, size) {
  const widths = { " ": 250, i: 278, j: 278, l: 278, I: 333, f: 333, t: 278, r: 333,
    ".": 250, ",": 250, ":": 278, ";": 278, "-": 333, "(": 333, ")": 333, "/": 278,
    m: 778, w: 722, M: 889, W: 944 };
  let units = 0;
  for (const ch of text) {
    if (widths[ch] !== undefined) units += widths[ch];
    else if (ch >= "0" && ch <= "9") units += 500;
    else if (ch >= "A" && ch <= "Z") units += 667;
    else units += 500;
  }
  return (units / 1000) * size;
}

// Build a real, minimal one-page PDF in the browser so the downloaded
// advisory_report.pdf opens in PDF readers (demo mode has no backend).
function demoReportPdf(district) {
  const pageWidth = 595; // A4 points
  const escape = (text) => text.replaceAll("\\", "\\\\").replaceAll("(", "\\(").replaceAll(")", "\\)");
  const styles = {
    title: { font: "/F2", size: 16, leading: 24 },
    heading: { font: "/F2", size: 12, leading: 20 },
    body: { font: "/F1", size: 12, leading: 18 },
  };
  let y = 780;
  const textOps = [];
  for (const line of demoReportLines(district)) {
    const style = styles[line.kind];
    if (line.text) {
      // Title/headings centred; content points left-aligned inside the border.
      const x = line.kind === "body"
        ? 64
        : Math.max(48, (pageWidth - timesWidth(line.text, style.size)) / 2);
      textOps.push(`${style.font} ${style.size} Tf`, `1 0 0 1 ${x.toFixed(1)} ${y} Tm`, `(${escape(line.text)}) Tj`);
    }
    y -= style.leading;
  }
  const content = [
    // Border line on all four sides of the page.
    "1.5 w", "36 36 523 770 re", "S",
    "BT", ...textOps, "ET",
  ].join("\n");
  const objects = [
    "<< /Type /Catalog /Pages 2 0 R >>",
    "<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
    "<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] /Contents 4 0 R /Resources << /Font << /F1 5 0 R /F2 6 0 R >> >> >>",
    `<< /Length ${content.length} >>\nstream\n${content}\nendstream`,
    "<< /Type /Font /Subtype /Type1 /BaseFont /Times-Roman >>",
    "<< /Type /Font /Subtype /Type1 /BaseFont /Times-Bold >>",
  ];
  let pdf = "%PDF-1.4\n";
  const offsets = [];
  objects.forEach((body, i) => {
    offsets.push(pdf.length);
    pdf += `${i + 1} 0 obj\n${body}\nendobj\n`;
  });
  const xref = pdf.length;
  pdf += `xref\n0 ${objects.length + 1}\n0000000000 65535 f \n`;
  offsets.forEach((offset) => { pdf += `${String(offset).padStart(10, "0")} 00000 n \n`; });
  pdf += `trailer\n<< /Size ${objects.length + 1} /Root 1 0 R >>\nstartxref\n${xref}\n%%EOF`;
  return pdf;
}

export async function demoDownload(path) {
  const { params } = parse(path);
  const district = districtById(params.get("district_id") || profile.district_id);
  return new Blob([demoReportPdf(district)], { type: "application/pdf" });
}
