import { useCallback, useEffect, useState } from "react";
import { api } from "../api/client.js";
import { useI18n } from "../i18n/index.jsx";
import { useCrops, useDistricts } from "../hooks/useDistricts.js";
import { Badge, Card, EmptyState, ErrorState, FactorRow, ScoreBar, SkeletonBlock } from "../components/ui.jsx";

const FACTOR_STATUS_LABEL = {
  positive: "rec.positive", limiting: "rec.limiting", missing: "rec.missing",
};

export default function RecommendationsPage() {
  const { t } = useI18n();
  const { districts } = useDistricts();
  const { crops } = useCrops();
  const [districtId, setDistrictId] = useState(null);
  const [data, setData] = useState(null);
  const [error, setError] = useState(null);
  const [loading, setLoading] = useState(true);

  const [mlForm, setMlForm] = useState({
    season: "Kharif", soil_ph: 6.5, nitrogen_kg_ha: 300,
    phosphorus_kg_ha: 30, potash_kg_ha: 150, mean_temp_c: 27, annual_rainfall_mm: 900,
  });
  const [mlResult, setMlResult] = useState(null);
  const [mlError, setMlError] = useState(null);
  const [mlBusy, setMlBusy] = useState(false);

  useEffect(() => {
    api.get("/users/me/profile").then((profile) => {
      if (profile?.district_id) setDistrictId(profile.district_id);
    }).catch(() => {});
  }, []);

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      setData(await api.get(`/recommendations?limit=10${districtId ? `&district_id=${districtId}` : ""}`));
    } catch (err) {
      setError(err.message);
      setData(null);
    }
    setLoading(false);
  }, [districtId]);

  useEffect(() => { load(); }, [load]);

  async function predict(event) {
    event.preventDefault();
    setMlBusy(true);
    setMlError(null);
    setMlResult(null);
    try {
      setMlResult(await api.post("/predictions", {
        ...mlForm,
        district_id: districtId ?? districts[0]?.id,
      }));
    } catch (err) {
      setMlError(err.status === 503 ? t("rec.modelUnavailable") : err.message);
    } finally {
      setMlBusy(false);
    }
  }

  const numField = "w-full border border-stone rounded-lg px-3 py-2";

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <h1 className="font-heading text-xl font-semibold text-forest">{t("rec.title")}</h1>
          <p className="text-sm text-charcoal/70">{t("rec.subtitle")}</p>
        </div>
        <label className="text-sm">
          <span className="block text-xs mb-1">{t("common.selectDistrict")}</span>
          <select value={districtId ?? ""} onChange={(e) => setDistrictId(Number(e.target.value))}
            className="border border-stone rounded-lg px-3 py-2">
            <option value="">{t("common.selectDistrict")}</option>
            {districts.map((d) => <option key={d.id} value={d.id}>{d.name}</option>)}
          </select>
        </label>
      </div>

      {error && <ErrorState message={error} onRetry={load} retryLabel={t("common.retry")} />}
      {loading && !data && <Card><SkeletonBlock lines={5} /></Card>}

      {data && (
        <>
          <div className="flex flex-wrap gap-2 text-xs">
            <Badge tone="sage">{t("common.score")} ≥ 75: highly suitable</Badge>
            <Badge tone={data.soil_available ? "olive" : "amber"}>
              {data.soil_available ? `soil: ${data.soil_source}` : "soil: missing"}
            </Badge>
            <Badge tone={data.weather_available ? "olive" : "amber"}>
              {data.weather_available ? "weather: live" : "weather: unavailable"}
            </Badge>
            <Badge tone="stone">{data.rainfall_basis}</Badge>
          </div>

          <div className="grid gap-4 md:grid-cols-2">
            {data.recommendations.map((rec) => (
              <Card key={rec.crop_code}
                title={`${rec.crop_name} · ${rec.crop_name_ta}`}
                subtitle={`${rec.category} · ${rec.seasons}`}>
                <div className="flex items-center justify-between">
                  <Badge tone={rec.score >= 75 ? "sage" : rec.score >= 55 ? "olive" : "gold"}>{rec.label}</Badge>
                  <span className="text-sm font-medium">{rec.score}/100 · {t("common.confidence")} {rec.confidence}</span>
                </div>
                <div className="mt-2"><ScoreBar score={rec.score} /></div>
                <details className="mt-3">
                  <summary className="text-sm underline cursor-pointer">{t("rec.factors")}</summary>
                  <ul className="mt-2 space-y-1.5">
                    {rec.factors.map((factor, index) => (
                      <li key={index}>
                        <Badge tone={factor.status === "positive" ? "sage" : factor.status === "limiting" ? "gold" : "stone"}>
                          {t(FACTOR_STATUS_LABEL[factor.status])}
                        </Badge>
                        <div className="mt-1"><FactorRow factor={factor} /></div>
                      </li>
                    ))}
                  </ul>
                </details>
                {rec.alternatives?.length > 0 && (
                  <p className="text-xs mt-3">{t("rec.alternatives")}: {rec.alternatives.join(", ")}</p>
                )}
                <details className="mt-2">
                  <summary className="text-xs underline cursor-pointer">{t("common.source")}</summary>
                  <ul className="text-[11px] list-disc pl-4 mt-1 space-y-0.5">
                    {rec.data_sources.map((source, index) => <li key={index}>{source}</li>)}
                  </ul>
                </details>
              </Card>
            ))}
          </div>

          <Card title="Limitations">
            <ul className="list-disc pl-5 text-sm space-y-1">
              {data.limitations.map((item, index) => <li key={index}>{item}</li>)}
            </ul>
          </Card>
        </>
      )}

      <Card title={t("rec.mlTitle")} subtitle={t("rec.mlSubtitle")}>
        <form onSubmit={predict} className="grid gap-3 md:grid-cols-4">
          <label className="text-sm">
            <span className="block text-xs mb-1">{t("rec.season")}</span>
            <select className={numField} value={mlForm.season}
              onChange={(e) => setMlForm({ ...mlForm, season: e.target.value })}>
              {["Kharif", "Rabi", "Summer"].map((s) => <option key={s}>{s}</option>)}
            </select>
          </label>
          {[
            ["soil_ph", t("soil.ph"), 0, 14, 0.1],
            ["nitrogen_kg_ha", t("soil.nitrogen"), 0, 2000, 1],
            ["phosphorus_kg_ha", t("soil.phosphorus"), 0, 2000, 1],
            ["potash_kg_ha", t("soil.potash"), 0, 5000, 1],
            ["mean_temp_c", t("rec.meanTemp"), -10, 55, 0.5],
            ["annual_rainfall_mm", t("rec.annualRain"), 0, 6000, 10],
          ].map(([key, label, min, max, step]) => (
            <label key={key} className="text-sm">
              <span className="block text-xs mb-1">{label}</span>
              <input type="number" className={numField} min={min} max={max} step={step}
                value={mlForm[key]}
                onChange={(e) => setMlForm({ ...mlForm, [key]: Number(e.target.value) })} />
            </label>
          ))}
          <button type="submit" disabled={mlBusy}
            className="bg-forest text-ivory rounded-lg px-4 py-2.5 md:col-span-4 disabled:opacity-60">
            {mlBusy ? t("common.loading") : t("rec.predictButton")}
          </button>
        </form>

        {mlError && <ErrorState message={mlError} />}
        {mlResult && (
          <div className="mt-4 border border-stone rounded-lg p-3 space-y-2">
            <p className="font-heading font-semibold text-forest">
              {mlResult.predicted_crop} · {(mlResult.probability * 100).toFixed(1)}%
            </p>
            <p className="text-xs text-charcoal/60">model: {mlResult.model_version ?? "—"}</p>
            <ul className="text-sm space-y-1">
              {mlResult.top_classes.slice(0, 5).map((entry) => (
                <li key={entry.crop} className="flex items-center gap-2">
                  <span className="w-40 truncate">{entry.crop}</span>
                  <span className="flex-1 bg-stone rounded-full h-2">
                    <span className="block h-2 bg-olive rounded-full" style={{ width: `${entry.probability * 100}%` }} />
                  </span>
                  <span className="text-xs w-12 text-right">{(entry.probability * 100).toFixed(0)}%</span>
                </li>
              ))}
            </ul>
            <details>
              <summary className="text-xs underline cursor-pointer">{t("common.explanation")}</summary>
              <p className="text-xs mt-1">{mlResult.explanation}</p>
              <ul className="text-[11px] list-disc pl-4 mt-1">
                {mlResult.feature_importances.slice(0, 8).map((entry) => (
                  <li key={entry.feature} className="font-mono">{entry.feature}: {entry.importance}</li>
                ))}
              </ul>
            </details>
          </div>
        )}
        {!mlResult && !mlError && <EmptyState message={t("rec.mlSubtitle")} />}
      </Card>
    </div>
  );
}
