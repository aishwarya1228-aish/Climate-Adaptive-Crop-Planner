import { useCallback, useEffect, useMemo, useState } from "react";
import { api } from "../api/client.js";
import { useI18n } from "../i18n/index.jsx";
import { useDistricts } from "../hooks/useDistricts.js";
import { Badge, Card, EmptyState, ErrorState, SkeletonBlock } from "../components/ui.jsx";
import { MonthlyRainChart, MonthlyTempChart, YearlyRainChart } from "../components/charts.jsx";

export default function HistoricalPage() {
  const { t } = useI18n();
  const { districts } = useDistricts();
  const [districtId, setDistrictId] = useState(null);
  const [fromYear, setFromYear] = useState("");
  const [toYear, setToYear] = useState("");
  const [applied, setApplied] = useState({ from: "", to: "" });
  const [data, setData] = useState(null);
  const [error, setError] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    api.get("/users/me/profile").then((profile) => {
      if (profile?.district_id) setDistrictId(profile.district_id);
    }).catch(() => {});
  }, []);

  const load = useCallback(async () => {
    if (!districtId) { setLoading(false); return; }
    setLoading(true);
    setError(null);
    const params = new URLSearchParams({ district_id: districtId });
    if (applied.from) params.set("from_year", applied.from);
    if (applied.to) params.set("to_year", applied.to);
    try {
      setData(await api.get(`/historical?${params.toString()}`));
    } catch (err) {
      setError(err.message);
    }
    setLoading(false);
  }, [districtId, applied]);

  useEffect(() => { load(); }, [load]);

  const years = useMemo(() => [...new Set((data?.months ?? []).map((m) => m.year))].sort(), [data]);
  const [selectedYear, setSelectedYear] = useState("");
  const effectiveYear = selectedYear || years[years.length - 1];

  const yearMonths = useMemo(
    () => (data?.months ?? []).filter((m) => m.year === effectiveYear),
    [data, effectiveYear],
  );

  const monthLabels = yearMonths.map((m) => new Date(effectiveYear, m.month - 1, 1).toLocaleString("en", { month: "short" }));

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <h1 className="font-heading text-xl font-semibold text-forest">{t("hist.title")}</h1>
          <p className="text-sm text-charcoal/70">{t("hist.subtitle")}</p>
        </div>
        <div className="flex flex-wrap gap-2 items-end">
          <label className="text-sm">
            <span className="block text-xs mb-1">{t("common.selectDistrict")}</span>
            <select value={districtId ?? ""} onChange={(e) => setDistrictId(Number(e.target.value))}
              className="border border-stone rounded-lg px-3 py-2">
              <option value="">{t("common.selectDistrict")}</option>
              {districts.map((d) => <option key={d.id} value={d.id}>{d.name}</option>)}
            </select>
          </label>
          <label className="text-sm">
            <span className="block text-xs mb-1">{t("hist.fromYear")}</span>
            <input type="number" value={fromYear} onChange={(e) => setFromYear(e.target.value)}
              className="border border-stone rounded-lg px-3 py-2 w-24" />
          </label>
          <label className="text-sm">
            <span className="block text-xs mb-1">{t("hist.toYear")}</span>
            <input type="number" value={toYear} onChange={(e) => setToYear(e.target.value)}
              className="border border-stone rounded-lg px-3 py-2 w-24" />
          </label>
          <button type="button" onClick={() => setApplied({ from: fromYear, to: toYear })}
            className="bg-forest text-ivory rounded-lg px-3 py-2 text-sm">
            {t("hist.apply")}
          </button>
        </div>
      </div>

      {error && <ErrorState message={error} onRetry={load} retryLabel={t("common.retry")} />}
      {loading && <Card><SkeletonBlock lines={5} /></Card>}
      {!districtId && <Card><EmptyState message={t("dash.setDistrictFirst")} /></Card>}

      {data && (
        <>
          <div className="flex flex-wrap gap-2 items-center">
            <Badge tone="stone">{t("common.historical")}</Badge>
            <Badge tone="sage">{t("hist.coverage")}: {data.coverage?.months_stored ?? 0} months</Badge>
            <Badge tone="olive">{data.district}</Badge>
            <select value={effectiveYear ?? ""} onChange={(e) => setSelectedYear(e.target.value)}
              className="border border-stone rounded-lg px-3 py-1.5 text-sm">
              {years.map((y) => <option key={y} value={y}>{y}</option>)}
            </select>
          </div>

          <div className="grid gap-4 lg:grid-cols-2">
            <Card title={`${t("hist.monthlyRain")} (${effectiveYear ?? ""})`}>
              {yearMonths.length ? (
                <MonthlyRainChart labels={monthLabels} series={yearMonths.map((m) => m.total_precip_mm ?? 0)} />
              ) : <EmptyState message={t("common.empty")} />}
            </Card>
            <Card title={`${t("hist.monthlyTemp")} (${effectiveYear ?? ""})`}>
              {yearMonths.length ? (
                <MonthlyTempChart labels={monthLabels} series={yearMonths.map((m) => m.avg_temp_c ?? 0)} />
              ) : <EmptyState message={t("common.empty")} />}
            </Card>
            <Card title={t("hist.yearlyRain")} className="lg:col-span-2">
              {data.years?.length ? (
                <YearlyRainChart labels={data.years.map((y) => y.year)}
                  series={data.years.map((y) => y.total_precip_mm ?? 0)} />
              ) : <EmptyState message={t("common.empty")} />}
            </Card>
          </div>

          <Card title={t("hist.seasonal")}>
            <div className="overflow-x-auto">
              <table className="w-full text-sm">
                <thead>
                  <tr className="text-left text-xs text-charcoal/60 border-b border-stone">
                    <th className="py-2 pr-4">season</th>
                    <th className="py-2 pr-4">mean monthly rainfall (mm)</th>
                    <th className="py-2 pr-4">mean temperature (°C)</th>
                  </tr>
                </thead>
                <tbody>
                  {Object.entries(data.seasonal ?? {}).map(([season, values]) => (
                    <tr key={season} className="border-b border-stone/70">
                      <td className="py-2 pr-4">{season.replace(/_/g, " ")}</td>
                      <td className="py-2 pr-4">{values.mean_monthly_precip_mm}</td>
                      <td className="py-2 pr-4">{values.mean_temp_c ?? "—"}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            <p className="text-xs text-charcoal/60 mt-3">
              {data.source} · {data.coverage?.start} → {data.coverage?.end}
            </p>
            <ul className="list-disc pl-5 text-xs text-charcoal/60 mt-2">
              {(data.limitations ?? []).map((item, index) => <li key={index}>{item}</li>)}
            </ul>
          </Card>
        </>
      )}
    </div>
  );
}
