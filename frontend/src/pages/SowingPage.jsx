import { useCallback, useEffect, useState } from "react";
import { api } from "../api/client.js";
import { useI18n } from "../i18n/index.jsx";
import { useCrops, useDistricts } from "../hooks/useDistricts.js";
import { Badge, Card, EmptyState, ErrorState, SkeletonBlock } from "../components/ui.jsx";

export default function SowingPage() {
  const { t } = useI18n();
  const { districts } = useDistricts();
  const { crops } = useCrops();
  const [districtId, setDistrictId] = useState(null);
  const [cropId, setCropId] = useState("");
  const [advisories, setAdvisories] = useState(null);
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
      setAdvisories(await api.get(`/sowing?${params.toString()}`));
    } catch (err) {
      setError(err.message);
    }
    setLoading(false);
  }, [districtId, cropId]);

  useEffect(() => { load(); }, [load]);

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <h1 className="font-heading text-xl font-semibold text-forest">{t("sowing.title")}</h1>
          <p className="text-sm text-charcoal/70">{t("sowing.subtitle")}</p>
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
      {advisories?.length === 0 && <Card><EmptyState message={t("common.empty")} /></Card>}

      <div className="grid gap-4 md:grid-cols-2">
        {(advisories ?? []).map((item) => (
          <Card key={item.crop_code}
            title={`${item.crop_name} · ${item.crop_name_ta}`}
            subtitle={item.window_label}>
            <div className="flex items-center justify-between">
              <Badge tone={item.status === "favorable" ? "sage" : item.status === "wait" ? "gold" : "stone"}>
                {t(`sowing.${item.status}`)}
              </Badge>
              <span className="text-xs">{t("common.confidence")}: {item.confidence}</span>
            </div>
            <p className="text-sm mt-2">
              <span className="text-charcoal/60">{t("sowing.dates")}: </span>
              {item.recommended_start} → {item.recommended_end}
            </p>
            <p className="text-sm mt-2">{item.explanation}</p>
            <details className="mt-2">
              <summary className="text-xs underline cursor-pointer">limitations</summary>
              <ul className="list-disc pl-4 text-xs space-y-0.5 mt-1">
                {item.limitations.map((limitation, index) => <li key={index}>{limitation}</li>)}
              </ul>
            </details>
          </Card>
        ))}
      </div>
    </div>
  );
}
