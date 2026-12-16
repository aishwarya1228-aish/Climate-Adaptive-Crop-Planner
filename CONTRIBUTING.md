# Contributing

## Ground rules (scientific integrity first)

1. Never commit secrets, credentials or `.env` files.
2. Never fabricate weather, soil, dataset, prediction or accuracy values. New data
   sources must be documented in `docs/DATA_SOURCES.md` with licence and limitations.
3. Do not mark features complete in `PROJECT_STATUS.md` or
   `REQUIREMENTS_TRACEABILITY.md` without executed verification evidence.

## Workflow

1. Create a feature branch from `main`.
2. Implement changes with tests:
   - Backend: extend `backend/tests/` (pytest).
   - Frontend: extend `frontend/src/tests/` (Vitest + RTL).
   - ML: keep dataset provenance updated in `datasets/dataset_card.json`.
3. Run the full verification loop locally:

   ```bash
   cd backend  && python -m pytest tests -v
   cd frontend && npm test && npm run build
   python ml/build_dataset.py && python ml/train.py
   ```

4. Update `CHANGELOG.md`, `PROJECT_STATUS.md` and (for behaviour changes)
   `docs/API_DOCUMENTATION.md`.
5. Open a pull request against `main`; CI must pass (backend tests, ML pipeline,
   frontend tests/build, Docker builds).

## Code style

- Backend: FastAPI routers stay thin; business logic lives in `app/services`;
  models in `app/models`; schemas in `app/schemas`. Type hints and Pydantic
  validation everywhere at the API boundary.
- Frontend: functional components, `useI18n()` for every user-facing string
  (add the key to both `en.json` and `ta.json`), shared UI primitives from
  `components/ui.jsx`, data access through `src/api/client.js` only.
- Design tokens: Tailwind palette `forest/botanical/sage/olive/ivory/stone/
  charcoal/gold`; fonts Plus Jakarta Sans (headings), Inter (body), Noto Sans Tamil
  (Tamil), JetBrains Mono (identifiers).

## Reporting issues

Include reproduction steps, expected vs actual behaviour, and — for data-related
issues — the exact API payload/response so provenance can be traced.
