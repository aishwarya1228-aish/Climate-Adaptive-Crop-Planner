import { useCallback, useEffect, useState } from "react";
import { api } from "../api/client.js";
import { useI18n } from "../i18n/index.jsx";
import { Badge, Card, EmptyState, ErrorState, SkeletonBlock, StatTile } from "../components/ui.jsx";

const TABS = [
  ["analytics", "admin.analytics"],
  ["users", "admin.users"],
  ["districts", "admin.districts"],
  ["crops", "admin.crops"],
  ["predictions", "admin.predictions"],
  ["models", "admin.models"],
  ["advisories", "admin.advisories"],
  ["audit", "admin.audit"],
  ["integration", "admin.weatherStatus"],
  ["broadcast", "admin.broadcastTitle"],
];

export default function AdminPage() {
  const { t } = useI18n();
  const [tab, setTab] = useState("analytics");
  const [state, setState] = useState({});
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);
  const [search, setSearch] = useState("");

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      if (tab === "analytics") {
        setState({ analytics: await api.get("/admin/analytics"), health: await api.get("/admin/system/health") });
      } else if (tab === "users") {
        setState({ users: await api.get(`/admin/users?q=${encodeURIComponent(search)}`) });
      } else if (tab === "districts") {
        setState({ districts: await api.get("/admin/districts") });
      } else if (tab === "crops") {
        setState({ crops: await api.get("/crops") });
      } else if (tab === "predictions") {
        setState({ predictions: await api.get("/predictions?page_size=100") });
      } else if (tab === "models") {
        setState({ models: await api.get("/predictions/models") });
      } else if (tab === "advisories") {
        setState({ advisories: await api.get("/admin/advisories") });
      } else if (tab === "audit") {
        setState({ audit: await api.get("/admin/audit-logs?page_size=100") });
      } else if (tab === "integration") {
        setState({ weather: await api.get("/admin/weather-status") });
      } else {
        setState({});
      }
    } catch (err) {
      setError(err.message);
    }
    setLoading(false);
  }, [tab, search]);

  useEffect(() => { load(); }, [load]);

  async function updateUser(user) {
    const nextRole = user.role === "admin" ? "farmer" : "admin";
    try {
      await api.patch(`/admin/users/${user.id}`, { role: nextRole });
      load();
    } catch (err) { setError(err.message); }
  }

  async function toggleActive(user) {
    try {
      await api.patch(`/admin/users/${user.id}`, { is_active: !user.is_active });
      load();
    } catch (err) { setError(err.message); }
  }

  async function updateRegion(district) {
    const region = window.prompt(`${t("admin.districts")} — region for ${district.name}`, district.region);
    if (!region) return;
    try {
      await api.patch(`/admin/districts/${district.id}`, { region });
      load();
    } catch (err) { setError(err.message); }
  }

  async function removeCrop(crop) {
    if (!window.confirm(`${t("common.delete")} ${crop.name}?`)) return;
    try {
      await api.del(`/admin/crops/${crop.id}`);
      load();
    } catch (err) { setError(err.message); }
  }

  async function broadcast(event) {
    event.preventDefault();
    const data = new FormData(event.target);
    try {
      await api.post("/admin/notifications/broadcast", {
        title: data.get("title"), body: data.get("body"), kind: data.get("kind"),
      });
      load();
    } catch (err) { setError(err.message); }
  }

  const table = (headers, rows) => (
    <div className="overflow-x-auto">
      <table className="w-full text-sm">
        <thead>
          <tr className="text-left text-xs text-charcoal/60 border-b border-stone">
            {headers.map((header) => <th key={header} className="py-2 pr-4 whitespace-nowrap">{header}</th>)}
          </tr>
        </thead>
        <tbody>{rows}</tbody>
      </table>
    </div>
  );

  return (
    <div className="space-y-6">
      <div>
        <h1 className="font-heading text-xl font-semibold text-forest">{t("admin.title")}</h1>
        <p className="text-sm text-charcoal/70">Role-protected administrative operations.</p>
      </div>

      <div role="tablist" className="flex gap-2 overflow-x-auto pb-1">
        {TABS.map(([key, label]) => (
          <button key={key} role="tab" aria-selected={tab === key} type="button" onClick={() => setTab(key)}
            className={`whitespace-nowrap px-3 py-1.5 rounded-lg text-sm border ${tab === key ? "bg-forest text-ivory border-forest" : "bg-white text-charcoal border-stone"}`}>
            {t(label)}
          </button>
        ))}
      </div>

      {error && <ErrorState message={error} onRetry={load} retryLabel={t("common.retry")} />}
      {loading && <Card><SkeletonBlock lines={4} /></Card>}

      {!loading && tab === "analytics" && state.analytics && (
        <div className="space-y-4">
          <div className="grid gap-4 grid-cols-2 md:grid-cols-4">
            <StatTile label={t("admin.totalUsers")} value={state.analytics.users} />
            <StatTile label={t("admin.districts")} value={state.analytics.districts} />
            <StatTile label={t("admin.crops")} value={state.analytics.crops} />
            <StatTile label={t("admin.predictions")} value={state.analytics.predictions} />
            <StatTile label={t("nav.soil")} value={state.analytics.soil_records} />
            <StatTile label={t("admin.advisories")} value={state.analytics.sowing_advisories} />
            <StatTile label={t("nav.risks")} value={state.analytics.risk_records} />
            <StatTile label={t("nav.reports")} value={state.analytics.reports} />
          </div>
          <Card title={t("admin.systemHealth")}>
            <ul className="text-sm space-y-1">
              <li>database: <Badge tone={state.health.database_ok ? "sage" : "red"}>{String(state.health.database_ok)}</Badge></li>
              <li>ML model: <Badge tone={state.health.ml_model_available ? "sage" : "amber"}>
                {state.health.ml_model_available ? state.health.ml_model_version : "not trained"}
              </Badge></li>
              {state.health.ml_metrics && (
                <li className="text-xs">test macro-F1: {state.health.ml_metrics?.test?.macro_f1 ?? "—"} · dataset rows: {state.health.ml_dataset_rows ?? state.health.ml_metrics?.dataset_rows ?? "—"}</li>
              )}
            </ul>
          </Card>
          <Card title={`${t("admin.districts")} / region`}>
            <ul className="text-sm flex flex-wrap gap-2">
              {Object.entries(state.analytics.districts_by_region).map(([region, count]) => (
                <li key={region}><Badge tone="olive">{region}: {count}</Badge></li>
              ))}
            </ul>
          </Card>
        </div>
      )}

      {!loading && tab === "users" && state.users && (
        <Card title={t("admin.users")} actions={
          <input placeholder={t("common.search")} value={search}
            onChange={(e) => setSearch(e.target.value)} className="border border-stone rounded-lg px-2 py-1 text-sm" />
        }>
          {table(["id", "email", t("admin.role"), t("admin.active"), "actions"],
            state.users.items.map((user) => (
              <tr key={user.id} className="border-b border-stone/70">
                <td className="py-2 pr-4">{user.id}</td>
                <td className="py-2 pr-4">{user.email}</td>
                <td className="py-2 pr-4"><Badge tone={user.role === "admin" ? "gold" : "sage"}>{user.role}</Badge></td>
                <td className="py-2 pr-4">{String(user.is_active)}</td>
                <td className="py-2 pr-4 flex gap-3">
                  <button type="button" onClick={() => updateUser(user)} className="text-xs underline text-forest">
                    role → {user.role === "admin" ? "farmer" : "admin"}
                  </button>
                  <button type="button" onClick={() => toggleActive(user)} className="text-xs underline text-red-700">
                    {user.is_active ? "deactivate" : "activate"}
                  </button>
                </td>
              </tr>
            )))}
        </Card>
      )}

      {!loading && tab === "districts" && state.districts && (
        <Card title={t("admin.districts")}>
          {table(["id", "name", "tamil", "region", "lat/lon", "action"],
            state.districts.map((district) => (
              <tr key={district.id} className="border-b border-stone/70">
                <td className="py-2 pr-4">{district.id}</td>
                <td className="py-2 pr-4">{district.name}</td>
                <td className="py-2 pr-4 ta">{district.name_ta}</td>
                <td className="py-2 pr-4"><Badge tone="olive">{district.region}</Badge></td>
                <td className="py-2 pr-4 font-mono text-xs">{district.latitude}, {district.longitude}</td>
                <td className="py-2 pr-4">
                  <button type="button" onClick={() => updateRegion(district)} className="text-xs underline text-forest">edit region</button>
                </td>
              </tr>
            )))}
        </Card>
      )}

      {!loading && tab === "crops" && state.crops && (
        <Card title={t("admin.crops")}>
          {table(["id", "code", "name", "category", "seasons", "action"],
            state.crops.map((crop) => (
              <tr key={crop.id} className="border-b border-stone/70">
                <td className="py-2 pr-4">{crop.id}</td>
                <td className="py-2 pr-4 font-mono text-xs">{crop.code}</td>
                <td className="py-2 pr-4">{crop.name} · <span className="ta">{crop.name_ta}</span></td>
                <td className="py-2 pr-4">{crop.category}</td>
                <td className="py-2 pr-4">{crop.seasons}</td>
                <td className="py-2 pr-4">
                  <button type="button" onClick={() => removeCrop(crop)} className="text-xs underline text-red-700">{t("common.delete")}</button>
                </td>
              </tr>
            )))}
          <p className="text-xs text-charcoal/60 mt-3">Crop create/update via documented REST API (see docs/API_DOCUMENTATION.md).</p>
        </Card>
      )}

      {!loading && tab === "predictions" && state.predictions && (
        <Card title={t("admin.predictions")}>
          {state.predictions.total === 0 ? <EmptyState message={t("common.empty")} /> :
            table(["id", "user", "crop", "probability", "created"],
              state.predictions.items.map((row) => (
                <tr key={row.id} className="border-b border-stone/70">
                  <td className="py-2 pr-4">{row.id}</td>
                  <td className="py-2 pr-4">{row.user_id ?? "—"}</td>
                  <td className="py-2 pr-4 font-mono text-xs">{row.predicted_crop}</td>
                  <td className="py-2 pr-4">{row.probability}</td>
                  <td className="py-2 pr-4">{row.created_at?.slice(0, 16)}</td>
                </tr>
              )))}
        </Card>
      )}

      {!loading && tab === "models" && state.models && (
        <Card title={t("admin.models")}>
          {state.models.length === 0 ? <EmptyState message={t("rec.modelUnavailable")} /> :
            table(["version", "algorithm", t("admin.macroF1"), t("admin.datasetRows"), "trained"],
              state.models.map((model) => (
                <tr key={model.id} className="border-b border-stone/70">
                  <td className="py-2 pr-4 font-mono text-xs">{model.version}</td>
                  <td className="py-2 pr-4">{model.algorithm}</td>
                  <td className="py-2 pr-4">{model.metrics?.test?.macro_f1 ?? "—"}</td>
                  <td className="py-2 pr-4">{model.dataset_rows}</td>
                  <td className="py-2 pr-4">{model.trained_at?.slice(0, 16)}</td>
                </tr>
              )))}
        </Card>
      )}

      {!loading && tab === "advisories" && state.advisories && (
        <Card title={t("admin.advisories")}>
          {state.advisories.total === 0 ? <EmptyState message={t("common.empty")} /> :
            table(["id", "user", "district", "crop", "window", "status", "created"],
              state.advisories.items.map((row) => (
                <tr key={row.id} className="border-b border-stone/70">
                  <td className="py-2 pr-4">{row.id}</td>
                  <td className="py-2 pr-4">{row.user_id ?? "—"}</td>
                  <td className="py-2 pr-4">{row.district_id}</td>
                  <td className="py-2 pr-4">{row.crop_id}</td>
                  <td className="py-2 pr-4">{row.recommended_start} → {row.recommended_end}</td>
                  <td className="py-2 pr-4"><Badge tone={row.status === "favorable" ? "sage" : "gold"}>{row.status}</Badge></td>
                  <td className="py-2 pr-4">{row.created_at?.slice(0, 16)}</td>
                </tr>
              )))}
        </Card>
      )}

      {!loading && tab === "audit" && state.audit && (
        <Card title={t("admin.audit")}>
          {table(["id", "user", "action", "resource", "detail", "created"],
            state.audit.items.map((row) => (
              <tr key={row.id} className="border-b border-stone/70">
                <td className="py-2 pr-4">{row.id}</td>
                <td className="py-2 pr-4">{row.user_id ?? "—"}</td>
                <td className="py-2 pr-4 font-mono text-xs">{row.action}</td>
                <td className="py-2 pr-4">{row.resource}</td>
                <td className="py-2 pr-4 max-w-xs truncate">{row.detail}</td>
                <td className="py-2 pr-4">{row.created_at?.slice(0, 16)}</td>
              </tr>
            )))}
        </Card>
      )}

      {!loading && tab === "integration" && state.weather && (
        <Card title={t("admin.weatherStatus")}>
          <dl className="text-sm space-y-2">
            <div className="flex gap-2"><dt className="w-44 text-charcoal/60">provider</dt><dd>{state.weather.provider}</dd></div>
            <div className="flex gap-2"><dt className="w-44 text-charcoal/60">{t("admin.providerReachable")}</dt>
              <dd><Badge tone={state.weather.provider_reachable ? "sage" : "red"}>{String(state.weather.provider_reachable)}</Badge></dd></div>
            <div className="flex gap-2"><dt className="w-44 text-charcoal/60">{t("admin.lastFetch")}</dt><dd>{state.weather.last_cache_fetch ?? "—"}</dd></div>
            <div className="flex gap-2"><dt className="w-44 text-charcoal/60">cached records</dt><dd>{state.weather.cached_records}</dd></div>
            <div className="flex gap-2"><dt className="w-44 text-charcoal/60">attribution</dt><dd className="text-xs">{state.weather.attribution}</dd></div>
          </dl>
        </Card>
      )}

      {!loading && tab === "broadcast" && (
        <Card title={t("admin.broadcastTitle")}>
          <form onSubmit={broadcast} className="space-y-3 max-w-xl">
            <label className="block text-sm">
              <span className="block text-xs mb-1">title</span>
              <input name="title" required className="w-full border border-stone rounded-lg px-3 py-2" />
            </label>
            <label className="block text-sm">
              <span className="block text-xs mb-1">body</span>
              <textarea name="body" required rows={3} className="w-full border border-stone rounded-lg px-3 py-2" />
            </label>
            <label className="block text-sm">
              <span className="block text-xs mb-1">kind</span>
              <select name="kind" className="border border-stone rounded-lg px-3 py-2">
                {["advisory", "climate_alert", "weather_alert", "system"].map((kind) => <option key={kind}>{kind}</option>)}
              </select>
            </label>
            <button type="submit" className="bg-forest text-ivory rounded-lg px-4 py-2.5">{t("admin.broadcastSend")}</button>
          </form>
        </Card>
      )}
    </div>
  );
}
