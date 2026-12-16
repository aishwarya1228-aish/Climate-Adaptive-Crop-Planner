import { useMemo, useState } from "react";
import { MapContainer, Marker, Popup, TileLayer, LayersControl } from "react-leaflet";
import L from "leaflet";
import { api } from "../api/client.js";
import { useI18n } from "../i18n/index.jsx";

const icon = new L.Icon.Default({ imagePath: "https://unpkg.com/leaflet@1.9.4/dist/images/" });

const REGION_COLORS = {
  Delta: "#173F35", Northern: "#777F52", Northwestern: "#244F43", Western: "#B69A61",
  Southern: "#777F52", Hill: "#A5B9A1",
};

function districtIcon(color) {
  return L.divIcon({
    className: "",
    html: `<span style="background:${color};width:12px;height:12px;border-radius:50%;display:inline-block;border:2px solid #F7F6F0"></span>`,
    iconSize: [12, 12],
  });
}

export default function MapView({ districts, farmerPosition, onSelectDistrict }) {
  const { t } = useI18n();
  const [popupWeather, setPopupWeather] = useState(null);
  const [loadingDistrict, setLoadingDistrict] = useState(null);

  const center = useMemo(() => [10.8, 78.4], []);

  async function loadWeather(district) {
    setLoadingDistrict(district.id);
    setPopupWeather(null);
    try {
      const payload = await api.get(`/weather/current?district_id=${district.id}`);
      setPopupWeather(payload);
    } catch (err) {
      setPopupWeather({ error: true });
    } finally {
      setLoadingDistrict(null);
    }
  }

  return (
    <div className="relative h-[520px] rounded-xl overflow-hidden border border-stone">
      <MapContainer center={center} zoom={7} scrollWheelZoom>
        <LayersControl position="topright">
          <LayersControl.BaseLayer checked name="OpenStreetMap">
            <TileLayer attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
              url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png" />
          </LayersControl.BaseLayer>
          <LayersControl.BaseLayer name="Terrain">
            <TileLayer attribution="Tiles &copy; Esri &mdash; Source: Esri, USGS"
              url="https://server.arcgisonline.com/ArcGIS/rest/services/World_Terrain_Base/MapServer/tile/{z}/{y}/{x}" />
          </LayersControl.BaseLayer>
        </LayersControl>
        {districts.map((d) => (
          <Marker key={d.id} position={[d.latitude, d.longitude]}
            icon={districtIcon(REGION_COLORS[d.region] || "#173F35")}
            eventHandlers={{ click: () => onSelectDistrict && onSelectDistrict(d) }}>
            <Popup>
              <div className="font-heading font-semibold">{d.name} / <span className="ta">{d.name_ta}</span></div>
              <p className="text-xs">{d.region} region</p>
              <button type="button" className="underline text-xs mt-1"
                onClick={() => loadWeather(d)}>
                {loadingDistrict === d.id ? t("common.loading") : t("nav.weather")} →
              </button>
              {popupWeather && !popupWeather.error && (
                <div className="text-xs mt-1">
                  <p>{t("dash.condition")}: {popupWeather.condition}</p>
                  <p>{t("dash.tempC")}: {popupWeather.temperature_c} °C</p>
                  <p>{t("dash.rainfallMm")}: {popupWeather.precipitation_mm} mm</p>
                </div>
              )}
              {popupWeather && popupWeather.error && <p className="text-xs">{t("common.error")}</p>}
            </Popup>
          </Marker>
        ))}
        {farmerPosition && (
          <Marker position={farmerPosition} icon={icon}>
            <Popup>{t("dash.welcome")}</Popup>
          </Marker>
        )}
      </MapContainer>
      <div className="absolute bottom-3 left-3 z-[500] bg-white/90 border border-stone rounded-lg px-3 py-2 text-xs">
        <p className="font-semibold mb-1">{t("admin.districts")}</p>
        {Object.entries(REGION_COLORS).map(([region, color]) => (
          <p key={region} className="flex items-center gap-1.5">
            <span className="inline-block w-2.5 h-2.5 rounded-full" style={{ background: color }} />
            {region}
          </p>
        ))}
      </div>
    </div>
  );
}
