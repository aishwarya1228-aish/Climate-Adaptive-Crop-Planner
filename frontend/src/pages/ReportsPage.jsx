import { useCallback, useEffect, useState } from "react";
import { api } from "../api/client.js";
import { useI18n } from "../i18n/index.jsx";
import { useCrops, useDistricts } from "../hooks/useDistricts.js";
import { Badge, Card, EmptyState, ErrorState, SkeletonBlock } from "../components/ui.jsx";

function downloadBlob(blob, filename) {
  const url = URL.createObjectURL(blob);
  const anchor = document.createElement("a");
  anchor.href = url;
  anchor.download = filename;
  anchor.click();
  URL.revokeObjectURL(url);
}

export default function ReportsPage() {
  const { t } = useI18n();
  const { districts } = useDistricts();
  const { crops } = useCrops();
  const [districtId, setDistrictId] = useState(null);
  const [cropId, setCropId] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState(null);
  const [history, setHistory] = useState(null);

  useEffect(() => {
    api.get("/users/me/profile").then((profile) => {
      if (profile?.district_id) setDistrictId(profile.district_id);
    }).catch(() => {});
  }, []);

  const loadHistory = useCallback(async () => {
    try {
      setHistory(await api.get("/reports"));
    } catch (err) {
      setError(err.message);
    }
  }, []);

  useEffect(() => { loadHistory(); }, [loadHistory]);

  async function generate() {
    if (!districtId) return;
    setBusy(true);
    setError(null);
    try {
      const params = { district_id: districtId };
      if (cropId) params.crop_id = cropId;
      const response = await api.postParams("/reports/advisory", params);
      const blob = await response.blob();
      downloadBlob(blob, `advisory_report.pdf`);
      loadHistory();
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  }

  async function downloadExisting(id) {
    try {
      downloadBlob(await api.download(`/reports/${id}`), `advisory_report_${id}.pdf`);
    } catch (err) {
      setError(err.message);
    }
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <h1 className="font-heading text-xl font-semibold text-forest">{t("report.title")}</h1>
          <p className="text-sm text-charcoal/70">{t("report.subtitle")}</p>
        </div>
        <div className="flex gap-2 items-end flex-wrap">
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
          <button type="button" onClick={generate} disabled={busy || !districtId}
            className="bg-forest text-ivory rounded-lg px-4 py-2.5 disabled:opacity-60">
            {busy ? t("report.generating") : t("common.generate")}
          </button>
        </div>
      </div>

      {error && <ErrorState message={error} retryLabel={t("common.retry")} onRetry={loadHistory} />}

      <Card title={t("report.history")}>
        {history === null && <SkeletonBlock lines={3} />}
        {history?.total === 0 && <EmptyState message={t("common.empty")} />}
        {history?.total > 0 && (
          <ul className="space-y-2">
            {history.items.map((item) => (
              <li key={item.id} className="border border-stone rounded-lg p-3 flex flex-wrap items-center justify-between gap-2">
                <div>
                  <p className="text-sm">{item.summary}</p>
                  <p className="text-xs text-charcoal/60">{item.generated_at?.slice(0, 16)}</p>
                </div>
                <div className="flex gap-2 items-center">
                  <Badge tone="stone">PDF</Badge>
                  <button type="button" onClick={() => downloadExisting(item.id)}
                    className="text-sm underline text-forest">{t("report.download")}</button>
                </div>
              </li>
            ))}
          </ul>
        )}
      </Card>
    </div>
  );
}
