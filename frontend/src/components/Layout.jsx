import { useEffect, useState } from "react";
import { NavLink, Outlet } from "react-router-dom";
import { Bell, Globe, LayoutDashboard, Leaf, LogOut, Map as MapIcon, CloudRain,
  Droplets, Sprout, CalendarClock, ShieldAlert, LineChart, FileText, Settings, User } from "lucide-react";
import { useAuth } from "../auth/AuthContext.jsx";
import { api } from "../api/client.js";
import { DEMO_MODE } from "../demo/demoApi.js";
import { useI18n } from "../i18n/index.jsx";

const NAV = [
  { to: "/app", key: "nav.dashboard", icon: LayoutDashboard, end: true },
  { to: "/app/weather", key: "nav.weather", icon: CloudRain },
  { to: "/app/soil", key: "nav.soil", icon: Droplets },
  { to: "/app/recommendations", key: "nav.recommendations", icon: Sprout },
  { to: "/app/sowing", key: "nav.sowing", icon: CalendarClock },
  { to: "/app/risks", key: "nav.risks", icon: ShieldAlert },
  { to: "/app/historical", key: "nav.historical", icon: LineChart },
  { to: "/app/map", key: "nav.map", icon: MapIcon },
  { to: "/app/reports", key: "nav.reports", icon: FileText },
  { to: "/app/profile", key: "nav.profile", icon: Settings },
];

const ADMIN_NAV = { to: "/app/admin", key: "nav.admin", icon: User };

export default function Layout() {
  const { user, logout } = useAuth();
  const { t, lang, setLang, isTamil } = useI18n();
  const [unread, setUnread] = useState(0);

  useEffect(() => {
    let active = true;
    api.get("/notifications/unread-count").then((body) => active && setUnread(body.unread)).catch(() => {});
    const timer = setInterval(() => {
      api.get("/notifications/unread-count").then((body) => active && setUnread(body.unread)).catch(() => {});
    }, 60000);
    return () => { active = false; clearInterval(timer); };
  }, []);

  const links = user?.role === "admin" ? [...NAV, ADMIN_NAV] : NAV;

  return (
    <div className="min-h-screen flex flex-col">
      <header className="bg-forest text-ivory sticky top-0 z-[600]">
        <div className="max-w-7xl mx-auto px-4 py-3 flex items-center justify-between gap-3">
          <div className="flex items-center gap-2">
            <Leaf className="w-6 h-6 text-sage" aria-hidden="true" />
            <div>
              <p className="font-heading font-semibold leading-tight">{t("common.appName")}</p>
              <p className="text-[11px] text-sage hidden sm:block">{t("common.tagline")}</p>
            </div>
          </div>
          <div className="flex items-center gap-2">
            <div className="flex items-center gap-1 text-sm bg-botanical rounded-lg p-1" role="group" aria-label="Language / மொழி">
              <Globe className="w-4 h-4 ml-1" aria-hidden="true" />
              <button type="button" onClick={() => setLang("en")} aria-pressed={lang === "en"}
                className={`rounded-md px-2 py-1 ${lang === "en" ? "bg-ivory text-forest font-semibold" : "text-ivory"}`}>
                English
              </button>
              <button type="button" onClick={() => setLang("ta")} aria-pressed={lang === "ta"}
                className={`ta rounded-md px-2 py-1 ${lang === "ta" ? "bg-ivory text-forest font-semibold" : "text-ivory"}`}>
                தமிழ்
              </button>
            </div>
            <NavLink to="/app/notifications" className="relative p-2 rounded-lg hover:bg-botanical"
              aria-label={t("nav.notifications")}>
              <Bell className="w-5 h-5" aria-hidden="true" />
              {unread > 0 && (
                <span className="absolute -top-0.5 -right-0.5 bg-gold text-forest text-[10px] font-bold rounded-full px-1.5">
                  {unread}
                </span>
              )}
            </NavLink>
            <button type="button" onClick={logout}
              className="flex items-center gap-1 text-sm bg-botanical hover:bg-sage/30 text-ivory rounded-lg px-2.5 py-1.5">
              <LogOut className="w-4 h-4" aria-hidden="true" />
              <span className="hidden sm:inline">{t("common.logout")}</span>
            </button>
          </div>
        </div>
        <nav aria-label="primary" className="bg-forest/95 border-t border-sage/20">
          <ul className="max-w-7xl mx-auto px-2 py-1 flex gap-1 overflow-x-auto text-sm">
            {links.map(({ to, key, icon: Icon, end }) => (
              <li key={to}>
                <NavLink to={to} end={end}
                  className={({ isActive }) =>
                    `flex items-center gap-1.5 whitespace-nowrap px-2.5 py-2 rounded-lg ${isActive ? "bg-ivory text-forest font-semibold" : "text-sage hover:bg-botanical"}`}>
                  <Icon className="w-4 h-4" aria-hidden="true" />
                  <span className={isTamil ? "ta" : ""}>{t(key)}</span>
                </NavLink>
              </li>
            ))}
          </ul>
        </nav>
      </header>
      <main className={`flex-1 max-w-7xl w-full mx-auto px-4 py-6 ${isTamil ? "ta" : ""}`}>
        {DEMO_MODE && (
          <p role="note" className="mb-4 rounded-lg border border-gold bg-gold/20 px-4 py-2.5 text-sm text-charcoal">
            <strong>Demo mode</strong> — sample data, backend not connected. Weather is live from
            Open-Meteo when available; recommendations use a simplified client-side scoring port.
            Run the FastAPI backend for the full system.
          </p>
        )}
        <Outlet />
      </main>
      <footer className="bg-stone/70 border-t border-stone text-xs text-charcoal/70 py-3">
        <div className="max-w-7xl mx-auto px-4 flex flex-wrap gap-x-4 gap-y-1 justify-between">
          <span>© {new Date().getFullYear()} AgroClimate Intelligence</span>
          <span>{t("weather.attribution")}</span>
          <span>lang={lang}</span>
        </div>
      </footer>
    </div>
  );
}
