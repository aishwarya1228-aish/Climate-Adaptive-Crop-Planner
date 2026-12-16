import { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { api } from "../api/client.js";
import { useAuth } from "../auth/AuthContext.jsx";
import { useI18n } from "../i18n/index.jsx";
import { useDistricts } from "../hooks/useDistricts.js";
import { Badge, Card, EmptyState, ErrorState, ScoreBar, SkeletonBlock, StatTile } from "../components/ui.jsx";

export default function Dashboard() {
  const { user } = useAuth();
  const { t } = useI18n();
  const { districts } = useDistricts();
  const [profile, setProfile] = useState(null);
  const [weather, setWeather] = useState(null);
  const [weatherError, setWeatherError] = useState(null);
  const [soil, setSoil] = useState(null);
  const [recs, setRecs] = useState(null);
  const [recError, setRecError] = useState(null);
  const [sowing, setSowing] = useState([]);
  const [risks, setRisks] = useState([]);
  const [notifications, setNotifications] = useState([]);

  const districtId = profile?.district_id ?? null;
  const districtName = districts.find((d) => d.id === districtId)?.name ?? null;

  const loadAll = useCallback(async () => {
    setWeather(null); setWeatherError(null); setRecError(null);
    const profile = await api.get("/users/me/profile").catch(() => null);
    setProfile(profile);
    const params = profile?.district_id ? `?district_id=${profile.district_id}` : "";
    if (!profile?.district_id && !(profile?.latitude && profile?.longitude)) {
      setRecs(null);
      return;
    }
    api.get(`/weather/current${params}`).then(setWeather).catch((e) => setWeatherError(e.message));
    api.get(`/soil/records/latest${profile?.district_id ? `?district_id=${profile.district_id}` : ""}`)
      .then(setSoil).catch(() => setSoil(null));
    api.get(`/recommendations?limit=4${profile?.district_id ? `&district_id=${profile.district_id}` : ""}`)
      .then(setRecs).catch((e) => setRecError(e.message));
    if (profile?.district_id) {
      api.get(`/risks?district_id=${profile.district_id}`).then(setRisks).catch(() => setRisks([]));
    }
    api.get("/notifications?only_unread=false&limit=5").then(setNotifications).catch(() => setNotifications([]));
  }, []);

  useEffect(() => { loadAll(); }, [loadAll]);

  useEffect(() => {
    if (recs?.recommendations?.length && districtId) {
      api.get(`/sowing?district_id=${districtId}`).then(setSowing).catch(() => setSowing([]));
    }
  }, [recs, districtId]);

  const loading = profile === null;

  return (
    <div className="space-y-6">
      <div>
        <h1 className="font-heading text-xl font-semibold text-forest">
          {t("dash.welcome")}, {user?.full_name}
        </h1>
        <p className="text-sm text-charcoal/70">
          {districtName ? `${districtName} district` : t("dash.setDistrictFirst")}
        </p>
      </div>

      {loading && <Card><SkeletonBlock lines={4} /></Card>}

      {!loading && !districtId && !(profile?.latitude && profile?.longitude) && (
        <Card title={t("dash.setDistrictFirst")} subtitle={t("nav.profile")}>
          <Link to="/app/profile" className="underline text-forest text-sm">{t("nav.profile")} →</Link>
        </Card>
      )}

      <div className="grid gap-4 md:grid-cols-4">
        <StatTile label={t("dash.condition")}
          value={weather ? weather.condition : weatherError ? "—" : "…"}
          hint={weather ? `${t("common.observed")} · ${weather.observed_at ?? ""}` : null} />
        <StatTile label={t("dash.tempC")} value={weather?.temperature_c != null ? `${weather.temperature_c} °C` : "—"} />
        <StatTile label={t("dash.humidity")} value={weather?.humidity_pct != null ? `${weather.humidity_pct} %` : "—"} />
        <StatTile label={t("dash.rainfallMm")} value={weather?.precipitation_mm != null ? `${weather.precipitation_mm} mm` : "—"} />
      </div>

      {weatherError && (
        <ErrorState message={weatherError} retryLabel={t("common.retry")} onRetry={loadAll} />
      )}

      <div className="grid gap-4 lg:grid-cols-2">
        <Card title={t("dash.topCrops")} subtitle={t("rec.subtitle")}>
          {recError && <ErrorState message={recError} onRetry={loadAll} retryLabel={t("common.retry")} />}
          {!recError && !recs && <EmptyState message={t("dash.setDistrictFirst")} />}
          {recs?.recommendations?.length ? (
            <ul className="space-y-4">
              {recs.recommendations.map((rec) => (
                <li key={rec.crop_code}>
                  <div className="flex items-center justify-between">
                    <div>
                      <p className="font-medium text-forest">{rec.crop_name}</p>
                      <p className="text-xs ta text-charcoal/70">{rec.crop_name_ta}</p>
                    </div>
                    <Badge tone={rec.score >= 75 ? "sage" : rec.score >= 55 ? "olive" : "gold"}>{rec.label}</Badge>
                  </div>
                  <div className="mt-2"><ScoreBar score={rec.score} /></div>
                  <p className="text-xs text-charcoal/60 mt-1">
                    {t("common.score")}: {rec.score}/100 · {t("common.confidence")}: {rec.confidence}
                  </p>
                </li>
              ))}
            </ul>
          ) : null}
        </Card>

        <Card title={t("dash.soilSnapshot")} subtitle={t("soil.provenanceNote")}>
          {soil ? (
            <dl className="grid grid-cols-2 gap-2 text-sm">
              <div><dt className="text-xs text-charcoal/60">{t("soil.soilType")}</dt><dd>{soil.soil_type}</dd></div>
              <div><dt className="text-xs text-charcoal/60">{t("soil.ph")}</dt><dd>{soil.ph ?? "—"}</dd></div>
              <div><dt className="text-xs text-charcoal/60">{t("soil.nitrogen")}</dt><dd>{soil.nitrogen_kg_ha ?? "—"}</dd></div>
              <div><dt className="text-xs text-charcoal/60">{t("soil.potash")}</dt><dd>{soil.potash_kg_ha ?? "—"}</dd></div>
              <div className="col-span-2"><Badge tone="stone">{soil.source}</Badge></div>
            </dl>
          ) : (
            <EmptyState message={t("dash.noSoil")} />
          )}
        </Card>

        <Card title={t("dash.sowingWindow")} subtitle={t("sowing.subtitle")}>
          {sowing.length ? (
            <ul className="space-y-2 text-sm">
              {sowing.slice(0, 3).map((item, index) => (
                <li key={index} className="border border-stone rounded-lg p-3">
                  <div className="flex justify-between">
                    <span className="font-medium">{item.crop_name} · {item.window_label}</span>
                    <Badge tone={item.status === "favorable" ? "sage" : item.status === "wait" ? "gold" : "stone"}>
                      {t(`sowing.${item.status}`)}
                    </Badge>
                  </div>
                  <p className="text-xs mt-1">{item.recommended_start} → {item.recommended_end}</p>
                </li>
              ))}
            </ul>
          ) : <EmptyState message={t("common.empty")} />}
        </Card>

        <Card title={t("dash.climateRisks")} subtitle={t("risks.subtitle")}>
          {risks.length ? (
            <ul className="space-y-2 text-sm">
              {risks.map((risk, index) => (
                <li key={index} className="flex items-start justify-between gap-2">
                  <span>{risk.risk_type.replace("_", " ")}</span>
                  <Badge tone={risk.severity === "high" ? "red" : risk.severity === "moderate" ? "amber" : "sage"}>
                    {t(`risks.${risk.severity}`)}
                  </Badge>
                </li>
              ))}
            </ul>
          ) : <EmptyState message={t("common.empty")} />}
        </Card>
      </div>

      <Card title={t("dash.notifications")}>
        {notifications.length ? (
          <ul className="space-y-2">
            {notifications.map((n) => (
              <li key={n.id} className="text-sm flex justify-between gap-2 border-b border-stone pb-2">
                <span>{n.title}</span>
                {n.is_read ? null : <Badge tone="gold">{t("notif.markRead")}</Badge>}
              </li>
            ))}
          </ul>
        ) : <EmptyState message={t("notif.empty")} />}
        <Link to="/app/notifications" className="text-sm underline text-forest">{t("nav.notifications")} →</Link>
      </Card>
    </div>
  );
}
