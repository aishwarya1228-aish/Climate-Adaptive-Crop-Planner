import { useCallback, useEffect, useState } from "react";
import { api } from "../api/client.js";
import { useI18n } from "../i18n/index.jsx";
import { useDistricts } from "../hooks/useDistricts.js";
import { Badge, Card, EmptyState, ErrorState, SkeletonBlock } from "../components/ui.jsx";
import { ForecastPrecipChart, ForecastTempChart } from "../components/charts.jsx";

export default function WeatherPage() {
  const { t } = useI18n();
  const { districts } = useDistricts();
  const [districtId, setDistrictId] = useState(null);
  const [current, setCurrent] = useState(null);
  const [forecast, setForecast] = useState(null);
  const [error, setError] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    api.get("/users/me/profile").then((profile) => {
      if (profile?.district_id) setDistrictId(profile.district_id);
    }).catch(() => {});
  }, []);

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    const params = districtId ? `?district_id=${districtId}` : "";
    try {
      setCurrent(await api.get(`/weather/current${params}`));
    } catch (err) {
      setError(err.message);
      setCurrent(null);
    }
    try {
      setForecast(await api.get(`/weather/forecast${params}`));
    } catch (err) {
      setForecast(null);
    }
    setLoading(false);
  }, [districtId]);

  useEffect(() => { load(); }, [load]);

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <h1 className="font-heading text-xl font-semibold text-forest">{t("weather.title")}</h1>
          <p className="text-sm text-charcoal/70">{t("weather.subtitle")}</p>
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

      <div className="grid gap-4 lg:grid-cols-2">
        <Card title={t("weather.currentTitle")}>
          {loading && <SkeletonBlock lines={3} />}
          {!loading && !current && <EmptyState message={t("common.empty")} />}
          {current && (
            <dl className="grid grid-cols-2 gap-3 text-sm">
              <div><dt className="text-xs text-charcoal/60">{t("dash.condition")}</dt><dd className="font-medium">{current.condition}</dd></div>
              <div><dt className="text-xs text-charcoal/60">{t("dash.tempC")}</dt><dd>{current.temperature_c} °C</dd></div>
              <div><dt className="text-xs text-charcoal/60">{t("dash.humidity")}</dt><dd>{current.humidity_pct} %</dd></div>
              <div><dt className="text-xs text-charcoal/60">{t("dash.rainfallMm")}</dt><dd>{current.precipitation_mm} mm</dd></div>
              <div><dt className="text-xs text-charcoal/60">{t("dash.wind")}</dt><dd>{current.wind_speed_kmh} km/h</dd></div>
              <div><dt className="text-xs text-charcoal/60">{t("soil.recordedAt")}</dt><dd>{current.observed_at ?? "—"}</dd></div>
              <div className="col-span-2 flex gap-2">
                <Badge tone="sage">{t("common.observed")}</Badge>
                {current.cached && <Badge tone="stone">{t("common.cached")}</Badge>}
              </div>
              <p className="col-span-2 text-xs text-charcoal/60">{t("weather.attribution")}</p>
            </dl>
          )}
        </Card>

        <Card title={t("weather.tempMax")}>
          {forecast ? <ForecastTempChart dates={forecast.dates} maxSeries={forecast.temp_max_c} minSeries={forecast.temp_min_c} />
            : <EmptyState message={t("common.empty")} />}
        </Card>

        <Card title={t("weather.precip")} className="lg:col-span-2">
          {forecast ? <ForecastPrecipChart dates={forecast.dates} series={forecast.precip_mm} />
            : <EmptyState message={t("common.empty")} />}
          <p className="text-xs text-charcoal/60 mt-2">
            {t("common.forecast")} · {t("weather.attribution")}
          </p>
        </Card>
      </div>
    </div>
  );
}
