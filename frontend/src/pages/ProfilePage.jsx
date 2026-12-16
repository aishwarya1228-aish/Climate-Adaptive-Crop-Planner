import { useEffect, useState } from "react";
import { api } from "../api/client.js";
import { useAuth } from "../auth/AuthContext.jsx";
import { useI18n } from "../i18n/index.jsx";
import { useDistricts } from "../hooks/useDistricts.js";
import { Card, EmptyState, ErrorState } from "../components/ui.jsx";

export default function ProfilePage() {
  const { t } = useI18n();
  const { user } = useAuth();
  const { districts } = useDistricts();
  const [form, setForm] = useState({ district_id: "", village: "", farm_size_acres: "", latitude: "", longitude: "" });
  const [message, setMessage] = useState(null);
  const [error, setError] = useState(null);
  const [pwMessage, setPwMessage] = useState(null);
  const [pwError, setPwError] = useState(null);

  useEffect(() => {
    api.get("/users/me/profile").then((profile) => {
      setForm({
        district_id: profile?.district_id ?? "",
        village: profile?.village ?? "",
        farm_size_acres: profile?.farm_size_acres ?? "",
        latitude: profile?.latitude ?? "",
        longitude: profile?.longitude ?? "",
      });
    }).catch((err) => setError(err.message));
  }, []);

  async function saveProfile(event) {
    event.preventDefault();
    setMessage(null);
    setError(null);
    const payload = {
      district_id: form.district_id ? Number(form.district_id) : null,
      village: form.village || null,
      farm_size_acres: form.farm_size_acres === "" ? null : Number(form.farm_size_acres),
      latitude: form.latitude === "" ? null : Number(form.latitude),
      longitude: form.longitude === "" ? null : Number(form.longitude),
    };
    try {
      await api.put("/users/me/profile", payload);
      setMessage("saved");
    } catch (err) {
      setError(err.message);
    }
  }

  async function changePassword(event) {
    event.preventDefault();
    setPwMessage(null);
    setPwError(null);
    const data = new FormData(event.target);
    try {
      await api.put("/users/me/password", {
        current_password: data.get("current_password"),
        new_password: data.get("new_password"),
      });
      setPwMessage("saved");
      event.target.reset();
    } catch (err) {
      setPwError(err.message);
    }
  }

  const field = "w-full border border-stone rounded-lg px-3 py-2";

  return (
    <div className="space-y-6 max-w-3xl">
      <div>
        <h1 className="font-heading text-xl font-semibold text-forest">{t("profile.title")}</h1>
        <p className="text-sm text-charcoal/70">{user?.email} · {user?.role}</p>
      </div>

      <Card title={t("profile.title")}>
        {error && <ErrorState message={error} />}
        <form onSubmit={saveProfile} className="grid gap-3 md:grid-cols-2">
          <label className="text-sm">
            <span className="block text-xs mb-1">{t("common.selectDistrict")}</span>
            <select className={field} value={form.district_id}
              onChange={(e) => setForm({ ...form, district_id: e.target.value })}>
              <option value="">{t("common.selectDistrict")}</option>
              {districts.map((d) => <option key={d.id} value={d.id}>{d.name}</option>)}
            </select>
          </label>
          <label className="text-sm">
            <span className="block text-xs mb-1">{t("profile.village")}</span>
            <input className={field} value={form.village}
              onChange={(e) => setForm({ ...form, village: e.target.value })} />
          </label>
          <label className="text-sm">
            <span className="block text-xs mb-1">{t("profile.farmSize")}</span>
            <input type="number" step="0.1" min="0" className={field} value={form.farm_size_acres}
              onChange={(e) => setForm({ ...form, farm_size_acres: e.target.value })} />
          </label>
          <label className="text-sm">
            <span className="block text-xs mb-1">{t("profile.latitude")}</span>
            <input type="number" step="0.0001" className={field} value={form.latitude}
              onChange={(e) => setForm({ ...form, latitude: e.target.value })} />
          </label>
          <label className="text-sm">
            <span className="block text-xs mb-1">{t("profile.longitude")}</span>
            <input type="number" step="0.0001" className={field} value={form.longitude}
              onChange={(e) => setForm({ ...form, longitude: e.target.value })} />
          </label>
          {message === "saved" && <p className="md:col-span-2 text-sm text-forest">✓ {t("common.save")}</p>}
          <button type="submit" className="md:col-span-2 bg-forest text-ivory rounded-lg px-4 py-2.5">
            {t("profile.saveProfile")}
          </button>
        </form>
      </Card>

      <Card title={t("profile.passwordTitle")}>
        <form onSubmit={changePassword} className="grid gap-3 md:grid-cols-2">
          <label className="text-sm">
            <span className="block text-xs mb-1">{t("profile.currentPassword")}</span>
            <input name="current_password" type="password" required className={field} />
          </label>
          <label className="text-sm">
            <span className="block text-xs mb-1">{t("profile.newPassword")}</span>
            <input name="new_password" type="password" required minLength={8} className={field} />
          </label>
          {pwError && <p role="alert" className="md:col-span-2 text-sm text-red-700">{pwError}</p>}
          {pwMessage === "saved" && <p className="md:col-span-2 text-sm text-forest">✓ {t("common.save")}</p>}
          <button type="submit" className="md:col-span-2 bg-forest text-ivory rounded-lg px-4 py-2.5">
            {t("profile.changePassword")}
          </button>
        </form>
      </Card>

      {!districts.length && <EmptyState message={t("common.empty")} />}
    </div>
  );
}
