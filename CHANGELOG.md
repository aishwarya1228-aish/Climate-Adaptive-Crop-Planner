# Changelog

All notable changes to AGROCLIMATE INTELLIGENCE are documented here.
The format follows Keep a Changelog; the project uses semantic-version style tags.

## [1.0.0] — 2026-12-16

### Added
- Complete monorepo: FastAPI backend, React/Vite/Tailwind frontend, ML pipeline,
  Docker Compose deployment, GitHub Actions CI, full documentation set.
- Authentication module: registration, login, JWT access/refresh, logout, password
  change, role-based authorization (farmer/admin), audit logging.
- Farmer dashboard aggregating weather, soil, recommendations, sowing windows,
  climate risks and notifications.
- Location intelligence: 38-district Tamil Nadu reference dataset, coordinate
  validation, nearest-district resolution, Leaflet map with region legend, layer
  controls and live weather popups.
- Weather intelligence: Open-Meteo current + forecast integration with caching,
  timeouts, observed/forecast labelling and CC BY 4.0 attribution.
- Soil intelligence: provenance-labelled soil records (measured/user/external/
  estimated), CRUD APIs and management UI; missing values never assumed.
- Crop recommendation engine: explainable weighted scoring over pH, N-P-K classes,
  temperature, rainfall normals and soil texture, with positive/limiting/missing
  factors, alternatives, sources and per-recommendation confidence.
- ML system: documented dataset builder (rule-engine labels), training of
  logistic regression / random forest / extra trees with stratified 60/20/20 split,
  selection by validation macro-F1, honest test metrics, Joblib artifacts, model
  version registry and prediction API with stored records and feature importances.
- Sowing advisory: crop-calendar windows with forecast-based readiness status,
  explanations, limitations and persisted advisory records.
- Climate risk analysis: heat stress, heavy rainfall (IMD classes), dry spell, cold
  stress and historical rainfall variability with severities and precautions; high
  severity creates user notifications.
- Historical climate analytics: ERA5 monthly/yearly aggregates persisted in the
  database, seasonal summaries, interactive charts, coverage and source details.
- Notifications: user notifications with unread counts, mark-as-read, admin
  broadcast.
- PDF advisory reports: ReportLab report bundling farmer/location, weather, soil,
  recommendations, sowing window, risks, sources and limitations; report history
  with re-download.
- Tamil/English localization with persistent preference and Noto Sans Tamil.
- Administrator dashboard: users, districts, crops, predictions, model versions,
  advisories, audit logs, analytics, weather integration status, system health,
  notification broadcast.
- Testing: backend unit/API/auth/engine/migration suites; frontend component, i18n
  switching and authentication-flow tests; CI workflow wiring all of them plus
  Docker builds.

See PROJECT_STATUS.md for the verified execution results of this release.
