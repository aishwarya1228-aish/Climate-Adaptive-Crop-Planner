# API Documentation (v1)

Base URL: `/api/v1`. Interactive OpenAPI docs at `/api/docs` (served by FastAPI).
All authenticated endpoints expect `Authorization: Bearer <access_token>`.
Responses are JSON unless noted; errors use `{"detail": "..."}` with status codes
400/401/403/404/409/422/429/503. List endpoints paginate with `page`/`page_size`
returning `{total, page, page_size, items}`.

## Health

| Method | Path | Auth | Notes |
| --- | --- | --- | --- |
| GET | `/api/v1/health` | — | DB connectivity + app version |
| GET | `/healthz` | — | liveness probe |

## Authentication (`/auth`)

- `POST /auth/register` — body `{email, password(≥8), full_name}`; returns token pair
  + role (always `farmer`). Rate-limited.
- `POST /auth/login` — `{email, password}` → token pair; failures audited. Rate-limited.
- `POST /auth/refresh` — `{refresh_token}` → new pair.
- `POST /auth/logout` — auth; audited, 204.

## Users (`/users`)

- `GET /users/me` → profile of the caller.
- `GET /users/me/profile` / `PUT /users/me/profile` — district, village, farm size,
  latitude/longitude (validated ranges).
- `PUT /users/me/password` — `{current_password, new_password}`.

## Districts and locations

- `GET /districts` — filters: `region`, `q`; returns all 38 districts with Tamil names
  and headquarters coordinates.
- `GET /districts/regions`, `GET /districts/{id}`.
- `POST /locations/validate?latitude=&longitude=` — bounding-box check plus nearest
  district with haversine distance.

## Crops (`/crops`)

- `GET /crops` — filters `category`, `season`.
- `GET /crops/{id}` — includes the full requirement record (pH/temperature/rainfall
  ranges, N-P-K demand classes, preferred soils, sowing windows, duration).

## Soil (`/soil`)

- `POST /soil/records` — body includes `source` ∈ measured_lab|user_entered|
  external_sourced|estimated, `soil_type`, optional numeric nutrients/pH/moisture,
  optional `district_id`. 201.
- `GET /soil/records` — caller's records (all users' for admins); filters
  `district_id`, `user_id`, `limit`.
- `GET /soil/records/latest?district_id=` — own latest, else district latest.
- `DELETE /soil/records/{id}` — owner or admin.

## Weather (`/weather`)

- `GET /weather/current?district_id=` — Open-Meteo observed conditions with
  attribution, `cached`/`stale` flags and observed timestamp; 503 when unreachable.
- `GET /weather/forecast?district_id=&days=` (1–16) — daily max/min temperature and
  precipitation with `data_type: forecast`.

## Recommendations (`/recommendations`)

- `GET /recommendations?district_id=&crop_id=&category=&limit=` — ranked crop list:
  `{score 0–100, label, factors[{factor,status ∈ positive|limiting|missing, detail}],
  alternatives, data_sources, confidence}` plus response-level soil/weather/rainfall
  availability flags and limitations.

## Predictions (`/predictions`)

- `POST /predictions` — body `{district_id, season, soil_ph, nitrogen_kg_ha,
  phosphorus_kg_ha, potash_kg_ha, mean_temp_c, annual_rainfall_mm}` → predicted crop,
  probability, top-5 classes, model version, feature importances and an explanation.
  Stores a prediction record. 503 when no trained artifacts exist.
- `GET /predictions` — own records (all for admins), paginated.
- `GET /predictions/models` — admin: registered model versions with metrics.

## Sowing advisory (`/sowing`)

- `GET /sowing?district_id=&crop_id=` — calendar-window advisory per crop:
  recommended date range, readiness `favorable|wait|monitor`, explanation,
  confidence and limitations; persists `sowing_advisories` rows.

## Climate risks (`/risks`)

- `GET /risks?district_id=&crop_id=` — risk objects `{risk_type, severity, detail,
  data_basis, precautions[]}`; persists records and emits a high-severity notification.

## Historical climate (`/historical`)

- `GET /historical?district_id=&years=&from_year=&to_year=` — monthly rows, annual
  totals, seasonal aggregates, rainfall normal, coverage and source/limitations.

## Notifications (`/notifications`)

- `GET /notifications?only_unread=&limit=`, `GET /notifications/unread-count`,
  `POST /notifications/{id}/read`.

## Reports (`/reports`)

- `POST /reports/advisory?district_id=&crop_id=` — returns `application/pdf` bytes
  (Content-Disposition attachment, `X-Report-Id` header) and stores history + file.
- `GET /reports` — paginated report history.
- `GET /reports/{id}` — re-download the stored PDF.

## Administration (`/admin`, admin role required)

- `GET /admin/users?q=&role=&page=` · `PATCH /admin/users/{id}` (`role`, `is_active`).
- `GET /admin/districts` · `PATCH /admin/districts/{id}?region=`.
- `POST /admin/crops` · `PUT /admin/crops/{id}` · `DELETE /admin/crops/{id}`
  (full crop + requirement payload).
- `GET /admin/analytics` — entity counts and districts-by-region.
- `GET /admin/advisories` — recent sowing advisories.
- `GET /predictions/models` — model registry (alias listing).
- `GET /admin/weather-status` — provider reachability, last cache fetch, record count.
- `GET /admin/system/health` — DB status, ML artifact availability and metrics.
- `POST /admin/notifications/broadcast` — fan-out notification to active users.
- `GET /admin/audit-logs` — paginated audit trail.

All admin mutations and authentication events are audit-logged.
