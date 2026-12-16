import { useCallback, useEffect, useState } from "react";
import { api } from "../api/client.js";
import { useI18n } from "../i18n/index.jsx";
import { useDistricts } from "../hooks/useDistricts.js";
import { Badge, Card, EmptyState, ErrorState, SkeletonBlock } from "../components/ui.jsx";

const SOURCES = [
  ["measured_lab", "soil.sourceMeasured"],
  ["user_entered", "soil.sourceUser"],
  ["external_sourced", "soil.sourceExternal"],
  ["estimated", "soil.sourceEstimated"],
];

export default function SoilPage() {
  const { t } = useI18n();
  const { districts } = useDistricts();
  const [records, setRecords] = useState(null);
  const [error, setError] = useState(null);
  const [formError, setFormError] = useState(null);
  const [saved, setSaved] = useState(false);

  const load = useCallback(async () => {
    setError(null);
    try {
      setRecords(await api.get("/soil/records?limit=20"));
    } catch (err) {
      setError(err.message);
    }
  }, []);

  useEffect(() => { load(); }, [load]);

  async function onSubmit(event) {
    event.preventDefault();
    setFormError(null);
    setSaved(false);
    const form = new FormData(event.target);
    const numberOrNull = (key) => {
      const raw = form.get(key);
      return raw === "" || raw == null ? null : Number(raw);
    };
    const payload = {
      district_id: form.get("district_id") ? Number(form.get("district_id")) : null,
      source: form.get("source"),
      soil_type: form.get("soil_type"),
      ph: numberOrNull("ph"),
      nitrogen_kg_ha: numberOrNull("nitrogen"),
      phosphorus_kg_ha: numberOrNull("phosphorus"),
      potash_kg_ha: numberOrNull("potash"),
      organic_carbon_pct: numberOrNull("organic_carbon"),
      soil_moisture_pct: numberOrNull("soil_moisture"),
      notes: form.get("notes") || null,
    };
    try {
      await api.post("/soil/records", payload);
      setSaved(true);
      event.target.reset();
      load();
    } catch (err) {
      setFormError(err.message);
    }
  }

  async function remove(id) {
    try {
      await api.del(`/soil/records/${id}`);
      load();
    } catch (err) {
      setError(err.message);
    }
  }

  const field = "w-full border border-stone rounded-lg px-3 py-2";

  return (
    <div className="space-y-6">
      <div>
        <h1 className="font-heading text-xl font-semibold text-forest">{t("soil.title")}</h1>
        <p className="text-sm text-charcoal/70">{t("soil.subtitle")} {t("soil.provenanceNote")}</p>
      </div>

      <Card title={t("soil.addTitle")}>
        <form onSubmit={onSubmit} className="grid gap-3 md:grid-cols-3">
          <label className="text-sm">
            <span className="block text-xs mb-1">{t("soil.soilType")}</span>
            <input name="soil_type" required minLength={2} className={field} placeholder="e.g., clay loam" />
          </label>
          <label className="text-sm">
            <span className="block text-xs mb-1">{t("soil.source")}</span>
            <select name="source" required className={field} defaultValue="measured_lab">
              {SOURCES.map(([value, key]) => <option key={value} value={value}>{t(key)}</option>)}
            </select>
          </label>
          <label className="text-sm">
            <span className="block text-xs mb-1">{t("common.selectDistrict")}</span>
            <select name="district_id" className={field}>
              <option value="">—</option>
              {districts.map((d) => <option key={d.id} value={d.id}>{d.name}</option>)}
            </select>
          </label>
          {[
            ["ph", t("soil.ph"), "0", "14", "0.1"],
            ["nitrogen", t("soil.nitrogen"), "0", "2000", "1"],
            ["phosphorus", t("soil.phosphorus"), "0", "2000", "1"],
            ["potash", t("soil.potash"), "0", "5000", "1"],
            ["organic_carbon", t("soil.organicCarbon"), "0", "20", "0.05"],
            ["soil_moisture", t("soil.soilMoisture"), "0", "100", "0.5"],
          ].map(([name, label, min, max, step]) => (
            <label key={name} className="text-sm">
              <span className="block text-xs mb-1">{label}</span>
              <input name={name} type="number" min={min} max={max} step={step} className={field} />
            </label>
          ))}
          <label className="text-sm md:col-span-3">
            <span className="block text-xs mb-1">{t("soil.notes")}</span>
            <input name="notes" className={field} />
          </label>
          {formError && <p role="alert" className="md:col-span-3 text-sm text-red-700">{formError}</p>}
          {saved && <p className="md:col-span-3 text-sm text-forest">✓ {t("common.save")}</p>}
          <button type="submit" className="md:col-span-3 bg-forest text-ivory rounded-lg px-4 py-2.5">
            {t("common.save")}
          </button>
        </form>
      </Card>

      <Card title={t("soil.title")}>
        {error && <ErrorState message={error} onRetry={load} retryLabel={t("common.retry")} />}
        {records === null && !error && <SkeletonBlock lines={4} />}
        {records !== null && records.length === 0 && <EmptyState message={t("soil.empty")} />}
        {records?.length > 0 && (
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead>
                <tr className="text-left text-xs text-charcoal/60 border-b border-stone">
                  <th className="py-2 pr-3">{t("soil.recordedAt")}</th>
                  <th className="py-2 pr-3">{t("soil.soilType")}</th>
                  <th className="py-2 pr-3">pH</th>
                  <th className="py-2 pr-3">N</th>
                  <th className="py-2 pr-3">P</th>
                  <th className="py-2 pr-3">K</th>
                  <th className="py-2 pr-3">OC%</th>
                  <th className="py-2 pr-3">{t("soil.source")}</th>
                  <th className="py-2"></th>
                </tr>
              </thead>
              <tbody>
                {records.map((r) => (
                  <tr key={r.id} className="border-b border-stone/70">
                    <td className="py-2 pr-3 whitespace-nowrap">{r.recorded_at?.slice(0, 16)}</td>
                    <td className="py-2 pr-3">{r.soil_type}</td>
                    <td className="py-2 pr-3">{r.ph ?? "—"}</td>
                    <td className="py-2 pr-3">{r.nitrogen_kg_ha ?? "—"}</td>
                    <td className="py-2 pr-3">{r.phosphorus_kg_ha ?? "—"}</td>
                    <td className="py-2 pr-3">{r.potash_kg_ha ?? "—"}</td>
                    <td className="py-2 pr-3">{r.organic_carbon_pct ?? "—"}</td>
                    <td className="py-2 pr-3"><Badge tone="stone">{r.source}</Badge></td>
                    <td className="py-2">
                      <button type="button" onClick={() => remove(r.id)}
                        className="text-xs underline text-red-700">{t("common.delete")}</button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </Card>
    </div>
  );
}
