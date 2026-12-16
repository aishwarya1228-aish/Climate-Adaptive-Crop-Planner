import { useCallback, useEffect, useState } from "react";
import { api } from "../api/client.js";
import { useI18n } from "../i18n/index.jsx";
import { useCrops, useDistricts } from "../hooks/useDistricts.js";
import { Badge, Card, EmptyState, ErrorState, SkeletonBlock } from "../components/ui.jsx";

export default function RisksPage() {
  const { t } = useI18n();
  const { districts } = useDistricts();
  const { crops } = useCrops();
  const [districtId, setDistrictId] = useState(null);
  const [cropId, setCropId] = useState("");
  const [risks, setRisks] = useState(null);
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
    try {
      const params = new URLSearchParams({ district_id: districtId });
      if (cropId) params.set("crop_id", cropId);
      setRisks(await api.get(`/risks?${params.toString()}`));
    } catch (err) {
      setError(err.message);
    }
    setLoading(false);
  }, [districtId, cropId]);

  useEffect(() => { load(); }, [load]);

  const severityTone = (severity) =>
    severity === "high" ? "red" : severity === "moderate" ? "amber" : "sage";

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <h1 className="font-heading text-xl font-semibold text-forest">{t("risks.title")}</h1>
          <p className="text-sm text-charcoal/70">{t("risks.subtitle")}</p>
        </div>
        <div className="flex gap-2">
          <label className="text-sm">
            <span className="block text-xs mb-1">{t("common.selectDistrict")}</span>
            <select value={districtId ?? ""} onChange={(e) => setDistrictId(Number(e.target.value))}
              className="border border-stone rounded-lg px-3 py-2">
              <option value="">{t("common.selectDistrict")}</option>
              {districts.map((d) => <option key={d.id} value={d.id}>{d.name}</option>)}
            </select>
          </label>
          <label className="text-sm">
            <span className="block text-xs mb-1">{t("common.selectCrop")}</span>
            <select value={cropId} onChange={(e) => setCropId(e.target.value)}
              className="border border-stone rounded-lg px-3 py-2">
              <option value="">{t("common.selectCrop")}</option>
              {crops.map((c) => <option key={c.id} value={c.id}>{c.name}</option>)}
            </select>
          </label>
        </div>
      </div>

      {error && <ErrorState message={error} onRetry={load} retryLabel={t("common.retry")} />}
      {loading && <Card><SkeletonBlock lines={4} /></Card>}
      {!districtId && <Card><EmptyState message={t("dash.setDistrictFirst")} /></Card>}
      {risks?.length === 0 && <Card><EmptyState message={t("common.empty")} /></Card>}

      <div className="grid gap-4 md:grid-cols-2">
        {(risks ?? []).map((risk, index) => (
          <Card key={index} title={risk.risk_type.replace(/_/g, " ").toUpperCase()}>
            <div className="flex items-center gap-2">
              <span className="text-xs text-charcoal/60">{t("risks.severity")}:</span>
              <Badge tone={severityTone(risk.severity)}>{t(`risks.${risk.severity}`)}</Badge>
            </div>
            <p className="text-sm mt-2">{risk.detail}</p>
            <p className="text-xs text-charcoal/60 mt-2">{t("risks.dataBasis")}: {risk.data_basis}</p>
            <details className="mt-2">
              <summary className="text-xs underline cursor-pointer">{t("risks.precautions")}</summary>
              <ul className="list-disc pl-4 text-xs mt-1">
                {risk.precautions.map((precaution, idx) => <li key={idx}>{precaution}</li>)}
              </ul>
            </details>
          </Card>
        ))}
      </div>
    </div>
  );
}
