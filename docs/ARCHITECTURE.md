# Architecture

## Overview

AgroClimate Intelligence is a modular monorepo with three deployable units — a React
SPA, a FastAPI REST backend, and a PostgreSQL database — plus an offline ML pipeline
that produces artifacts consumed by the backend at runtime.

```
Browser (React SPA)
   │  same-origin /api proxy (Vite dev server or nginx)
   ▼
FastAPI backend (/api/v1)
   ├── routers (thin HTTP layer)
   ├── services (weather client, context, recommendation engine,
   │             sowing advisor, risk analyzer, ML runtime, PDF builder, audit)
   ├── SQLAlchemy ORM models ── Alembic migrations ── PostgreSQL
   └── external calls ──► Open-Meteo forecast + ERA5 archive APIs (CC BY 4.0)

ML pipeline (offline): ml/build_dataset.py ─► datasets/crop_suitability_dataset.csv
                        ml/train.py ─► ml/artifacts/{model.joblib, metadata.json}
                                          ▲ loaded by backend ML runtime
```

## Backend layering

- `app/core` — configuration (pydantic-settings), security (PBKDF2 + PyJWT),
  rate limiting.
- `app/db` — engine/session, declarative base, bootstrap initialization.
- `app/models` — ORM entities grouped by domain (users, geography, crops, soil,
  weather, ml, advisory, ops).
- `app/schemas` — Pydantic request/response contracts.
- `app/api/v1/endpoints` — one router per functional module; dependency injection
  supplies the DB session and the authenticated user/admin.
- `app/services` — all domain logic, deliberately separated from HTTP concerns:
  - `weather_client.py`: provider integration, timeouts, graceful `WeatherError`.
  - `context.py`: location resolution, weather caching, soil evidence selection,
    historical archive aggregation (single source of truth for evidence assembly).
  - `recommendation_engine.py`: dependency-free explainable scoring core (also the
    ML label source — one documented rule set shared by API and training).
  - `sowing_advisor.py`, `risk_analyzer.py`: pure decision services over calendar
    windows, forecast summaries and IMD rainfall classes.
  - `ml_service.py`: artifact loading, vectorization, prediction, model registry sync.
  - `pdf_report.py`: ReportLab assembly of advisory reports.
  - `audit.py`: audit-trail writer.

## Frontend structure

- `src/api/client.js`: fetch wrapper with bearer auth, single 401 refresh attempt,
  blob downloads; tokens in `localStorage` with an application logout event.
- `src/auth/AuthContext.jsx`: session state, login/register/logout.
- `src/i18n`: language provider + `en.json`/`ta.json` dictionaries; persistence and
  `<html lang>` updates.
- `src/components`: layout shell (header, nav, language toggle, notification bell),
  UI primitives (cards, badges, skeletons, empty/error states, score bars),
  Chart.js wrappers, Leaflet map view.
- `src/pages`: one page per module plus the admin console; every page uses the same
  loading → error → empty → data lifecycle.

## Cross-cutting decisions

1. **Evidence over assumption:** recommendation/risk inputs carry availability
   flags; missing evidence excludes a factor, lowers confidence and is shown to the
   user rather than defaulted.
2. **One rule set, two consumers:** the suitability engine is pure Python so the ML
   dataset builder imports it directly; labels can never drift from API behaviour.
3. **Caching with honesty:** weather payloads are cached with fetch timestamps and
   flagged `cached`/`stale`; historical aggregates persist monthly rows keyed by
   district/year/month and refresh from the archive when coverage is incomplete.
4. **Stateless auth, auditable mutations:** JWTs plus an append-only audit table.
5. **Database parity:** identical models back SQLite (tests/bootstrap) and PostgreSQL
   (production) through one Alembic migration verified both ways.

## Failure modes

| Failure | Behaviour |
| --- | --- |
| Open-Meteo unreachable | endpoints return 503 with actionable detail; engine marks temperature/rainfall factors `missing`; last cache row may be served flagged `stale` |
| ML artifacts absent | prediction endpoint returns 503 with the exact training command; admin model view shows "not trained" |
| Invalid/expired token | 401; client attempts one refresh, then emits logout |
| Role violation | 403 for admin routes; audit trail records attempts |
| Malformed payload | 422 with pydantic error details |
