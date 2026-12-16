# Testing

## Backend (pytest)

Location: `backend/tests/`. SQLite with an isolated throwaway database; provider
calls are monkeypatched to `WeatherError` wherever determinism is required.

| Suite | Coverage |
| --- | --- |
| `test_engine.py` | password-free core: NPK class thresholds; nutrient adequacy ratios; full-evidence scoring (positive pH/rainfall factors, high label, confidence); missing-evidence handling (zero score, all factors `missing`, reduced confidence — proving values are never assumed); limiting-factor path; ranking with alternatives and source lists; sowing window selection incl. year wrap; advisory readiness with and without forecast; risk analyzer heat/heavy-rain/drought/variability classification and empty-input behaviour |
| `test_auth.py` | PBKDF2 hash round-trip + malformed-hash rejection; register/login/refresh/logout flow; refresh-token type confusion rejected; wrong password 401; 422 validation; protected routes 401 without token; admin routes 403 for farmer role; registration cannot self-assign admin role |
| `test_api.py` | health + DB check; district catalogue (38 rows, Tamil names, regions); crop catalogue + detail requirements; location validation inside/outside Tamil Nadu; profile update round-trip; soil record create/list/latest/delete with provenance; recommendations degradation under provider outage (missing factors surfaced); sowing + risks endpoints offline; PDF report generation (content-type + `%PDF` magic bytes + history row); notification listing/unread count; prediction endpoint contract (200 prediction or honest 503); admin operations (user listing, analytics counts, broadcast recipients, audit-trail assertions incl. `auth.login` and `admin.broadcast`, weather status, system health) |
| `test_migrations.py` | Alembic `upgrade head` then `downgrade base` against a fresh SQLite database in a temp directory |

Run: `cd backend && python -m pytest tests -v`.

## Frontend (Vitest + React Testing Library)

Location: `frontend/src/tests/`.

| Suite | Coverage |
| --- | --- |
| `ui.test.jsx` | Card/badge/score-bar rendering with accessible score label; empty state |
| `i18n.test.jsx` | English default, persistent Tamil switch (localized Tamil strings rendered), missing-key fallback |
| `authflow.test.jsx` | Localized auth form labels/controls; login submission stores access/refresh tokens from the API response (mocked fetch) |

Run: `cd frontend && npm test` (single-run mode). Production build verification:
`npm run build`.

## ML pipeline verification

- `python ml/build_dataset.py` — dataset row count, class distribution printed and
  dataset card written.
- `python ml/train.py` — cleaning report, per-model validation macro-F1, selected
  model, honest test metrics, artifact persistence.
CI executes both steps on every push/pull request and uploads artifacts.

## Verification policy

A module is marked complete in `PROJECT_STATUS.md`/`REQUIREMENTS_TRACEABILITY.md`
only with executed command evidence recorded there. Provider-dependent live checks
(weather reachability, archive refresh) are additionally exercised through the admin
weather-status/system-health endpoints and documented with their outcomes.
