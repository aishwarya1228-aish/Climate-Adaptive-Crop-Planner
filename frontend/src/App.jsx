import { Navigate, Route, Routes } from "react-router-dom";
import { DEMO_MODE } from "./demo/demoApi.js";
import { useAuth } from "./auth/AuthContext.jsx";
import Layout from "./components/Layout.jsx";
import AuthPage from "./pages/AuthPage.jsx";
import Dashboard from "./pages/Dashboard.jsx";
import WeatherPage from "./pages/WeatherPage.jsx";
import SoilPage from "./pages/SoilPage.jsx";
import RecommendationsPage from "./pages/RecommendationsPage.jsx";
import SowingPage from "./pages/SowingPage.jsx";
import RisksPage from "./pages/RisksPage.jsx";
import HistoricalPage from "./pages/HistoricalPage.jsx";
import MapPage from "./pages/MapPage.jsx";
import NotificationsPage from "./pages/NotificationsPage.jsx";
import ReportsPage from "./pages/ReportsPage.jsx";
import ProfilePage from "./pages/ProfilePage.jsx";
import AdminPage from "./pages/AdminPage.jsx";

function Protected({ children, adminOnly = false }) {
  const { user, loading } = useAuth();
  if (loading) return <p className="p-6 text-charcoal/70">Loading…</p>;
  if (!user) return <Navigate to="/auth" replace />;
  if (adminOnly && user.role !== "admin") return <Navigate to="/app" replace />;
  return children;
}

export default function App() {
  return (
    <Routes>
      <Route path="/" element={<Navigate to={DEMO_MODE ? "/app" : "/auth"} replace />} />
      <Route path="/auth" element={<AuthPage />} />
      <Route path="/app" element={<Protected><Layout /></Protected>}>
        <Route index element={<Dashboard />} />
        <Route path="weather" element={<WeatherPage />} />
        <Route path="soil" element={<SoilPage />} />
        <Route path="recommendations" element={<RecommendationsPage />} />
        <Route path="sowing" element={<SowingPage />} />
        <Route path="risks" element={<RisksPage />} />
        <Route path="historical" element={<HistoricalPage />} />
        <Route path="map" element={<MapPage />} />
        <Route path="notifications" element={<NotificationsPage />} />
        <Route path="reports" element={<ReportsPage />} />
        <Route path="profile" element={<ProfilePage />} />
        <Route path="admin" element={<Protected adminOnly><AdminPage /></Protected>} />
      </Route>
      <Route path="*" element={<Navigate to={DEMO_MODE ? "/app" : "/auth"} replace />} />
    </Routes>
  );
}
