# AGROCLIMATE INTELLIGENCE

**Climate-Adaptive Crop Planning and Sowing Advisory Platform** — Tamil Nadu, India.
Turning climate data into smarter agricultural decisions.

**Live demo (GitHub Pages, sample data):** https://aishwarya1228-aish.github.io/Climate-Adaptive-Crop-Planner/ — a clearly-labelled demo build; the full system runs the FastAPI backend with PostgreSQL (see `docs/DEPLOYMENT.md`).

AgroClimate Intelligence is a full-stack climate-intelligence SaaS that combines live
Open-Meteo weather, ERA5 historical climate, farmer-managed soil records, a documented
crop requirement knowledge base, an explainable rule-based suitability engine, and a
trained ML classifier to help farmers answer two questions: *which crops suit my land*
and *when should I sow*. Every recommendation is explainable, evidence-labelled, and
explicit about missing data and uncertainty.

## Product modules

1. Authentication and role-based access (farmer / admin, JWT access + refresh)
2. Farmer dashboard (weather, soil, recommendations, sowing window, risks, notifications)
3. Location intelligence (38 Tamil Nadu districts, validation, nearest-district, Leaflet map)
4. Weather intelligence (Open-Meteo current + forecast, caching, attribution, observed vs forecast labelling)
5. Soil intelligence (records with provenance labels; missing values are never assumed)
6. Crop recommendation engine (explainable scoring with positive/limiting/missing factors)
7. Machine learning system (documented dataset build, training, honest evaluation, version registry, prediction API)
8. Sowing date advisory (crop calendar windows + forecast-based readiness)
9. Climate risk analysis (heat stress, heavy rainfall, dry spell, cold stress, rainfall variability)
10. Historical climate analysis (monthly/seasonal/yearly ERA5 charts with coverage info)
11. Geospatial intelligence (district map, layer controls, live weather popups, legend)
12. Administrator dashboard (users, districts, crops, predictions, models, advisories, audit logs, analytics, health)
13. PDF advisory reports (ReportLab, includes limitations and data sources)
14. Tamil and English interface (persistent switch, Noto Sans Tamil, localized labels)
15. Notification system (climate alerts on high-severity risks, admin broadcasts, read/unread)

## Repository structure

```
frontend/   React + Vite + Tailwind SPA (pages, i18n, charts, Leaflet map, tests)
backend/    FastAPI app (API v1 routers, services, SQLAlchemy models, Alembic, pytest)
ml/         Dataset builder + model training/evaluation scripts
datasets/   Generated training dataset + dataset card (built by ml/build_dataset.py)
docs/       Architecture, database, API, ML methodology, data sources, security, testing, deployment
scripts/    Local run helpers (PowerShell)
deployment/ Docker Compose stack (PostgreSQL + backend + frontend)
.github/     CI workflow (backend tests, ML pipeline, frontend tests/build, docker build)
```

## Technology stack

- **Frontend:** React 18, JavaScript, Vite, Tailwind CSS, React Router, Chart.js +
  react-chartjs-2, React Leaflet, Lucide React
- **Backend:** Python, FastAPI, Pydantic, SQLAlchemy 2, Alembic, REST `/api/v1`
- **Database:** PostgreSQL (production; Docker), SQLite (local tests/dev bootstrap)
- **ML:** scikit-learn, pandas, NumPy, Joblib
- **Testing:** pytest, Vitest + React Testing Library
- **DevOps:** Docker, Docker Compose, GitHub Actions

## Local development (quick start)

Requirements: Python 3.12+, Node.js 20+.

```bash
# Backend
cd backend
python -m pip install -r requirements.txt
$env:DATABASE_URL = "sqlite:///./agroclimate.db"     # PowerShell (Windows)
$env:JWT_SECRET    = "dev-secret-change-me"
python -m uvicorn app.main:app --reload --port 8000

# Frontend (new terminal)
cd frontend
npm install
npm run dev            # http://localhost:5173 (proxies /api to :8000)
```

The SQLite bootstrap path creates the schema, seeds the 38 districts and 18 crop
records, and registers the admin account when `ADMIN_EMAIL`/`ADMIN_PASSWORD` are set.
Interactive API docs: `http://localhost:8000/api/docs`.

## PostgreSQL setup (production parity)

```bash
cd deployment
docker compose up --build
# backend applies Alembic migrations on start:
#   docker compose exec backend python -m alembic upgrade head   (if needed)
```

Migrations can also be run directly:

```bash
cd backend
# with DATABASE_URL=postgresql+psycopg://agro:agro@localhost:5432/agroclimate
python -m alembic upgrade head
python -m alembic downgrade base     # verify reversibility
```

## Machine learning pipeline

```bash
python ml/build_dataset.py   # builds datasets/crop_suitability_dataset.csv + card
python ml/train.py           # trains 3 models, selects by validation macro-F1,
                             # saves ml/artifacts/{model.joblib, metadata.json,
                             #                   evaluation_report.json}
```

The backend prediction API (`POST /api/v1/predictions`) loads these artifacts,
registers the model version, and stores every prediction with its explanation.
**Honesty note:** training labels are derived from the documented rule engine, so
metrics measure how well the model approximates that engine — not agronomic field
accuracy. See `docs/ML_METHODOLOGY.md`.

## Testing

```bash
cd backend && python -m pytest tests -v      # unit, API, auth, engine, migrations
cd frontend && npm test                      # Vitest + RTL component/i18n/auth tests
cd frontend && npm run build                 # production build verification
```

See `docs/TESTING.md` and `PROJECT_STATUS.md` for executed results.

## Security highlights

- PBKDF2-HMAC-SHA256 password hashing (600k iterations), JWT access/refresh tokens
- Role-based authorization on every admin endpoint; audit logging of auth/admin actions
- Pydantic input validation everywhere; parameterized SQLAlchemy (no raw SQL)
- Rate limiting on register/login/refresh; CORS allow-list from environment config
- Secrets only via environment variables; `.env.example` documents every variable

See `docs/SECURITY.md`.

## Documentation index

`PROJECT_STATUS.md` · `REQUIREMENTS_TRACEABILITY.md` · `docs/ARCHITECTURE.md` ·
`docs/DATABASE_DESIGN.md` · `docs/API_DOCUMENTATION.md` · `docs/ML_METHODOLOGY.md` ·
`docs/DATA_SOURCES.md` · `docs/SECURITY.md` · `docs/TESTING.md` · `docs/DEPLOYMENT.md` ·
`CONTRIBUTING.md` · `CHANGELOG.md`

## Attribution

Weather and historical climate data by [Open-Meteo.com](https://open-meteo.com/)
(CC BY 4.0). Map tiles © OpenStreetMap contributors. Reference data sources and their
limitations are listed in `docs/DATA_SOURCES.md`.

## Known limitations

- District coordinates are district-headquarters approximations; rainfall/temperature
  values are ERA5 grid data, not station observations at farm level.
- Crop requirement ranges are compiled agronomic references, not local field trials.
- ML labels are engine-derived (see ML methodology); the model is a decision-support aid.
- PDF reports render in English only (ReportLab core fonts); Tamil UI support is in the web app.
