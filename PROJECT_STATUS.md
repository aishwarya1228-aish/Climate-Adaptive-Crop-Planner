# PROJECT STATUS — AGROCLIMATE INTELLIGENCE

Last updated: 2026-12-22 (runtime verification executed; see ledger).

## Overall state

**Code-complete for all 15 modules; runtime verification executed 2026-12-22.**
Backend pytest (31 passed), frontend Vitest (7 passed), frontend production
build, GitHub Pages demo build, and the ML dataset/training pipeline were run
for real; actual outputs are recorded in the ledger below. Three backend bugs
found by the first test run (missing `String` import, a `float(...)` schema
typo, sowing dates inserted as strings) and two frontend test bugs were fixed.
Docker compose smoke test and live weather-provider check remain unexecuted.

## Implemented and present in the repository

- **Monorepo layout:** `frontend/`, `backend/`, `ml/`, `datasets/`, `docs/`,
  `scripts/`, `deployment/`, `.github/workflows/ci.yml`; git repo initialized on
  branch `main`; `.gitignore` + `.env.example` present; no secrets committed.
- **Database (code):** 15 SQLAlchemy model tables (users, farmer_profiles, districts,
  crops, crop_requirements, soil_records, weather_records, historical_weather,
  ml_model_versions, predictions, sowing_advisories, climate_risk_records,
  notifications, advisory_reports, audit_logs) with PK/FK/unique/check/index
  definitions; Alembic config, env and reviewed initial migration `0001_initial`
  (full upgrade + downgrade). Seed data: 38 Tamil Nadu districts (HQ coordinates,
  Tamil names, regions) and 18 crops with documented requirement records
  (`backend/app/seed/data/*.json`) — provenance and limits in docs/DATA_SOURCES.md.
- **Backend (code):** FastAPI app with `/api/v1` routers for auth, users,
  districts, locations, crops, soil, weather, recommendations, predictions, sowing,
  risks, historical, notifications, reports, admin and health; PBKDF2+JWT auth with
  refresh; RBAC; rate limiting; audit logging; Pydantic schemas; services for
  Open-Meteo current/forecast/archive integration with caching/timeouts/attribution,
  evidence-context assembly, explainable recommendation engine (shared with ML),
  sowing advisor, risk analyzer (IMD rainfall classes), ML runtime + model registry
  sync, ReportLab PDF generation; SQLite bootstrap path and PostgreSQL seeding path.
- **ML pipeline (code):** `ml/build_dataset.py` (documented grids → rule-engine
  labels; writes dataset + dataset card), `ml/train.py` (clean/dedupe, stratified
  60/20/20 split, LogisticRegression/RandomForest/ExtraTrees, validation macro-F1
  selection, honest test metrics incl. confusion matrix, Joblib artifacts +
  metadata.json + evaluation_report.json). Artifacts NOT yet generated on this
  machine (execution blocked).
- **Frontend (code):** Vite + React + Tailwind SPA with design tokens (specified
  palette/fonts), auth context with token refresh, English/Tamil i18n dictionaries
  with persistence, layout shell (language toggle, notification bell, role-aware
  nav), reusable UI primitives with loading/empty/error states, Chart.js forecast/
  historical charts, Leaflet district map with legend/layers/weather popups, pages:
  auth, dashboard, weather, soil (CRUD + provenance), recommendations (explainable
  factors + ML prediction panel), sowing, risks, historical analytics, map,
  notifications, PDF reports (generate/download/history), profile/password, admin
  console (users/districts/crops/predictions/models/advisories/audit/analytics/
  weather status/system health/broadcast). Vitest tests for UI components, i18n
  switching and the auth flow.
- **DevOps (code):** backend & frontend Dockerfiles with healthchecks, nginx proxy
  config, docker-compose (PostgreSQL + backend + frontend), GitHub Actions CI
  (backend tests, ML pipeline with artifact upload, frontend tests/build, Docker
  builds), PowerShell run helpers.
- **Documentation:** README, this file, REQUIREMENTS_TRACEABILITY.md,
  docs/{ARCHITECTURE, DATABASE_DESIGN (Mermaid ER), API_DOCUMENTATION,
  ML_METHODOLOGY, DATA_SOURCES, SECURITY, TESTING, DEPLOYMENT}.md, CONTRIBUTING.md,
  CHANGELOG.md.

## Verification status (honest ledger)

| Check | Command | Result |
| --- | --- | --- |
| Frontend dependency install | `npm install` (frontend) | ✅ executed successfully (`node_modules` present) |
| Backend dependency install | `pip install -r backend/requirements.txt` (venv, Python 3.12)` | ✅ executed successfully 2026-12-22 |
| Backend pytest suite | `cd backend && python -m pytest tests -q` | ✅ 31 passed (2026-12-22, after fixing 3 bugs found by the run) |
| Alembic upgrade/downgrade | `python -m alembic upgrade head` / `downgrade base` | ✅ executed via tests/test_migrations.py in the 2026-12-22 pytest run (31 passed) |
| ML dataset build | `python ml/build_dataset.py` | ✅ 12,000 rows written to datasets/crop_suitability_dataset.csv (2026-12-22) |
| ML training/evaluation | `python ml/train.py` | ✅ RandomForest selected (validation macro-F1 0.8585 vs ExtraTrees 0.8016, LogisticRegression 0.4753); test accuracy 0.9329, macro-F1 0.8152 on 2,400 rows. Labels are rule-engine-derived: metrics measure approximation of the engine, NOT agronomic field accuracy. |
| Frontend tests | `cd frontend && npm test` | ✅ 7 passed, 3 files (2026-12-22, after fixing 2 test bugs) |
| Frontend production build | `cd frontend && npm run build` | ✅ built successfully; also verified with GitHub Pages base path + demo mode, assets served under /Climate-Adaptive-Crop-Planner/ |
| Live weather provider check | admin weather-status endpoint | ⛔ NOT executed |
| Docker compose stack | `docker compose up --build` | ⛔ NOT executed |

## GitHub Pages demo deployment (2026-12-22)

`.github/workflows/pages.yml` builds the frontend with
`VITE_BASE_PATH=/Climate-Adaptive-Crop-Planner/` and `VITE_DEMO_MODE=true`
(clearly-labelled sample data, live Open-Meteo weather, no backend) and
deploys to GitHub Pages at
https://aishwarya1228-aish.github.io/Climate-Adaptive-Crop-Planner/ once the
repository owner enables Pages (one-time). Note: pushing the workflow file
via the Muse GitHub App failed with 403 (no `workflows` permission), so a
prebuilt demo is also committed under `docs/`; enabling Pages from branch
`main` folder `/docs` deploys it without the workflow.
The full system still needs the FastAPI backend + PostgreSQL (see
docs/DEPLOYMENT.md).

## Environment blockers encountered (original author's machine, 2026-12-16)

1. `python -m pip <anything>` exits with code 1 and prints nothing; `python -m
   ensurepip --upgrade` also fails silently. Python itself runs (3.14.10,
   `sys.executable` resolves). Several invocation attempts also surfaced
   "The system cannot find the path specified." even for plain `python -c`.
2. The background-process control used for the first install attempt reported the
   process ended with no retrievable output; npm (Node 26) worked fine in the
   foreground.
3. Conclusion: this shell/Python install combination cannot currently install
   packages, so backend test execution and ML training were impossible here.

## Exact remaining tasks to resume (in order)

1. Restore a working Python toolchain (e.g. reinstall Python 3.12/3.13 or repair
   pip via `python -m ensurepip` from an elevated shell, or create a venv with a
   healthy interpreter), then verify: `python -m pip --version`.
2. `cd backend && python -m pip install -r requirements.txt`.
3. `cd backend && python -m pytest tests -v` — fix any failures; record the real
   summary line here.
4. `python ml/build_dataset.py && python ml/train.py` — record dataset row count,
   per-model validation macro-F1, selected algorithm and test metrics here, and
   refresh docs/ML_METHODOLOGY references if numbers differ from expectations.
5. `cd frontend && npm test && npm run build` — record outcomes here.
6. Optional live checks: start backend (`scripts/run_backend.ps1`), register a
   farmer, set district, exercise weather/recommendations/sowing/risks/reports
   endpoints (or observe graceful 503s offline) and note results.
7. `cd deployment && docker compose up --build` smoke test if Docker is available.
8. Commit the repository (`git add -A && git commit`) and push to the intended
   GitHub remote; add screenshots to README afterwards.
9. Re-verify every acceptance item in REQUIREMENTS_TRACEABILITY.md and only then
   flip statuses from Pending-verification to Verified.

## Known limitations (carried into docs)

- ML labels derive from the documented rule engine; metrics approximate the engine
  and must never be described as agronomic validation accuracy.
- District coordinates are HQ approximations; climate series are ERA5 grid values.
- Crop ranges are compiled agronomic references, not local field trials.
- PDF reports render English only (ReportLab core fonts); Tamil lives in the web UI.
- Rate limiter is in-memory (single instance) — Redis backend is a future upgrade.
- Docker/backend images could be further hardened with a non-root user.
