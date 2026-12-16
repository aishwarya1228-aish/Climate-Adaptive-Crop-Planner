import { useEffect, useState } from "react";
import { api } from "../api/client.js";
import { useI18n } from "../i18n/index.jsx";
import { useDistricts } from "../hooks/useDistricts.js";
import { Card, ErrorState, SkeletonBlock } from "../components/ui.jsx";
import MapView from "../components/MapView.jsx";

export default function MapPage() {
  const { t } = useI18n();
  const { districts, error } = useDistricts();
  const [farmerPosition, setFarmerPosition] = useState(null);

  useEffect(() => {
    api.get("/users/me/profile").then((profile) => {
      if (profile?.latitude && profile?.longitude) {
        setFarmerPosition([profile.latitude, profile.longitude]);
      }
    }).catch(() => {});
  }, []);

  return (
    <div className="space-y-6">
      <div>
        <h1 className="font-heading text-xl font-semibold text-forest">{t("nav.map")}</h1>
        <p className="text-sm text-charcoal/70">
          District headquarters markers by agro-region. Click a marker, then the weather link, for live conditions.
        </p>
      </div>
      {error && <ErrorState message={error} retryLabel={t("common.retry")} />}
      {!districts.length && !error && <Card><SkeletonBlock lines={4} /></Card>}
      {districts.length > 0 && (
        <MapView districts={districts} farmerPosition={farmerPosition} />
      )}
      <p className="text-xs text-charcoal/60">
        Map tiles &copy; OpenStreetMap contributors · {t("weather.attribution")}
      </p>
    </div>
  );
}
