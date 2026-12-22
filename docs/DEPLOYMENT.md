# Deployment

## Environments

| Environment | Database | Notes |
| --- | --- | --- |
| Local dev | SQLite (`sqlite:///./agroclimate.db`) | schema bootstrap + reference seeding on startup |
| Local parity / production | PostgreSQL 16 | Alembic migrations; reference seeding idempotent |

## Configuration

Copy `.env.example` to `.env` (never commit it) and set:

- `DATABASE_URL` — `postgresql+psycopg://user:pass@host:5432/agroclimate`
- `JWT_SECRET` — long random string
- `CORS_ORIGINS` — exact origins allowed to call the API
- `ML_ARTIFACTS_DIR` — directory holding `model.joblib`/`metadata.json`
- `REPORTS_DIR` — writable directory for generated PDFs
- `ADMIN_EMAIL`, `ADMIN_PASSWORD` (bootstrap only) — first admin account seeding

The weather integration needs no credentials (Open-Meteo, CC BY 4.0, attribution
kept in all payloads and reports).

## GitHub Pages demo (frontend only)

`.github/workflows/pages.yml` publishes a clearly-labelled demo build
(`VITE_DEMO_MODE=true`, sample data in the browser, live Open-Meteo weather,
no backend) to https://aishwarya1228-aish.github.io/Climate-Adaptive-Crop-Planner/
on every push to `main`. One-time setup by the repository owner:
Settings → Pages → Source: "GitHub Actions".

Fallback if the workflow file cannot be pushed (the Muse GitHub App lacks
the `workflows` permission, verified 2026-12-22 with a 403 on tree creation):
a prebuilt demo is committed under `docs/` (`docs/index.html`, `docs/404.html`,
`docs/assets/`). In that case set Settings → Pages → Source: "Deploy from a
branch", Branch: `main`, Folder: `/docs`. Regenerate after frontend changes:

```bash
cd frontend
VITE_BASE_PATH=/Climate-Adaptive-Crop-Planner/ VITE_DEMO_MODE=true npm run build
cp dist/index.html ../docs/index.html
cp dist/index.html ../docs/404.html
cp dist/assets/* ../docs/assets/
``` To point the Pages frontend at a
hosted backend instead, build with `VITE_API_BASE_URL=https://<backend>/api/v1`
and demo mode off, and allow the Pages origin in the backend `CORS_ORIGINS`.

## Docker Compose (recommended)

```bash
cd deployment
docker compose up --build
```

Services:

- `db` — PostgreSQL 16 with healthcheck and named volume.
- `backend` — builds `backend/Dockerfile`, runs `alembic upgrade head` then
  `uvicorn app.main:app` on :8000; mounts `ml/artifacts` read-only at
  `/ml_artifacts` and a reports volume at `/reports`; container healthcheck hits
  `/healthz`.
- `frontend` — builds `frontend/Dockerfile` (Vite build → nginx), serves :8080 and
  proxies `/api` to the backend service.

After the stack is up: open `http://localhost:8080`, register a farmer, set a
district profile, and (to enable ML predictions) train artifacts and mount/copy
them into the shared `ml/artifacts` directory, then restart the backend so the
version registry syncs.

## Manual deployment outline

1. Provision PostgreSQL; create database and user.
2. Backend host: install `backend/requirements.txt`; export env vars; run
   `python -m alembic upgrade head`; serve with
   `uvicorn app.main:app --host 0.0.0.0 --port 8000` behind TLS-terminating proxy.
3. Frontend host: `npm ci && npm run build`; serve `dist/` with nginx proxying
   `/api` to the backend (see `frontend/nginx.conf`).
4. ML host/job: run `python ml/build_dataset.py && python ml/train.py`; publish
   `ml/artifacts` where the backend can read them.

## CI/CD

`.github/workflows/ci.yml` runs on pushes/PRs to `main`:

1. **backend-tests** — installs pinned requirements, runs the full pytest suite on
   SQLite with a CI JWT secret.
2. **ml-pipeline** — rebuilds the dataset, retrains/evaluates models, uploads
   artifacts (model, metadata, evaluation report, dataset card).
3. **frontend-build** — `npm install`, `npm test`, `npm run build`.
4. **docker-build** — after backend tests and frontend build succeed, builds both
   production images.

Promote to a registry/deployment target by adding a deploy job that consumes the
built images and runs the same health checks (`/healthz`, `/api/v1/health`).

## Operational checks after deployment

- `GET /healthz` → alive; `GET /api/v1/health` → database true.
- Admin console → Weather Integration shows provider reachability and last cache
  fetch; System Health shows database and ML artifact status.
- Alembic versioning: `alembic current` reports `0001`.
