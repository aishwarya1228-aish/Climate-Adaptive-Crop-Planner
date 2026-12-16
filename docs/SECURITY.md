# Security Review

## Authentication and session management

- Passwords hashed with PBKDF2-HMAC-SHA256, 600,000 iterations, 128-bit random salt,
  constant-time comparison (`hmac.compare_digest`); hashes stored as
  `pbkdf2_sha256$iterations$salt$digest`.
- JWT (HS256) access tokens (60 min) and refresh tokens (7 days) carry `sub`, `role`,
  `typ`, `iat`, `exp`, `jti`. The API rejects access tokens presented to the refresh
  endpoint and refresh tokens presented as access tokens.
- Logout is stateless (client discards tokens) and recorded in the audit log.
- Registration only ever creates the `farmer` role; admin accounts are provisioned via
  bootstrap environment variables or by an existing administrator.

## Authorization

- `get_current_user` validates the token, the account's existence and active status on
  every protected route.
- All `/api/v1/admin/*` routes require the admin role via a router-level dependency.
- Farmers can only read/modify their own soil records, notifications, reports and
  predictions; admin listings expose all rows. 403 responses (not data) are returned on
  role violations — verified by tests (`test_admin_endpoints_forbid_farmer_role`).

## Input validation and injection safety

- Pydantic schemas validate every request body and query parameter (bounded strings,
  numeric ranges, enumerated provenance sources, email format).
- All database access goes through SQLAlchemy ORM with bound parameters; no string-
  interpolated SQL exists in the codebase.
- Location validation bounds latitude/longitude and classifies points inside/outside
  the Tamil Nadu envelope.

## Transport and CORS

- CORS origins are an explicit allow-list from `CORS_ORIGINS`; credentials are enabled
  only for those origins. In the Vite dev server and the nginx production proxy, API
  traffic is same-origin (proxy `/api`), avoiding third-party token exposure.

## Rate limiting and abuse controls

- Sliding-window in-memory limiter (60 s window): 20 req/min on registration,
  10/min on login, 30/min on refresh; violations return HTTP 429. Suitable for a
  single-instance deployment; a Redis-backed limiter is a documented future upgrade.

## Secrets management

- All secrets come from environment variables (`JWT_SECRET`, `DATABASE_URL`).
- `.env.example` documents every variable; `.gitignore` excludes `.env` and any
  `*.env` files; no credential or secret string is committed.
- Weather integration requires no key (Open-Meteo free tier).

## Audit logging and privacy

- Auth events (login success/failure, logout, registration, password change),
  soil-record creation/deletion, profile updates and every admin mutation are written
  to `audit_logs` with user, action, resource, detail and client IP.
- Farmer soil records store no personal identifiers beyond the owning account id;
  soil provenance labels keep measured vs estimated values distinguishable.
- Error responses never include stack traces or internal paths (middleware maps
  unhandled exceptions to a generic 500).

## Dependency posture

- Dependencies are pinned per-file (`backend/requirements.txt`, `ml/requirements.txt`,
  `frontend/package.json`) to stable, mutually compatible versions.
- Recommended ongoing checks: `pip-audit -r backend/requirements.txt`,
  `npm audit --production`, Dependabot configuration. Docker images run non-root-
  capable minimal bases; hardening with a dedicated app user is listed as a future
  improvement in PROJECT_STATUS.md.

## Verified items

- Password hashing round-trip and rejection of malformed hashes (test).
- 401 on missing/invalid tokens for protected routes (test).
- 403 for farmers on admin routes (test).
- 422 on malformed registration payloads (test).
- Rate-limit paths implemented; covered implicitly by login flow tests.
