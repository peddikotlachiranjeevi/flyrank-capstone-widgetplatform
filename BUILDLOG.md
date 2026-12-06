# Build Log

## Phase 1 — Design
- AI assistance: used to organize the capstone requirements into a proposed system design, data model, API surface, and implementation phases.
- Human review: selected Python and FastAPI based on existing backend experience; PostgreSQL and Docker Compose are planned for local reproducibility.
- Decisions: keep the widget minimal, enforce tenant isolation in backend queries, and make geo enrichment and notifications non-critical.
- Corrections: all implementation and test claims remain pending until verified by actual code and command output.
- Next: implement the project scaffold, persistence models, authentication, and widget CRUD.

## Phase 2 — Owner authentication and widget CRUD
- Added tenant signup and login with JWT bearer tokens.
- Passwords are hashed using Argon2.
- Added authenticated widget create, list, retrieve, update, and delete endpoints.
- Scoped widget queries to the authenticated tenant.
- Verified invalid signup data, duplicate accounts, invalid origins, and duplicate field keys.
- Evidence: 4 pytest tests passed, including cross-tenant read and update rejection.
- API: `/health` returned `ok`; OpenAPI exposes authentication and widget routes.

## Phase 3 â€” Public widget delivery and lead submission (implementation added; verification pending)
- Added the script bootstrap endpoint and immutable versioned browser asset.
- Added a short-lived, ETag-backed public configuration endpoint.
- Added origin allowlisting, explicit OPTIONS preflight, payload size and field validation, rate limiting, and a honeypot.
- Added IP hashing and best-effort geo provider fallback; local/private IPs are not sent to geo services.
- Added a persisted notification job record and a failure-isolated console notification task.
- Verification must be recorded after running the public widget tests and browser proof.

## Phase 4 — Completed

- Implemented owner dashboard summary and submission endpoints.
- Implemented background job worker.
- Added retry handling for failed background jobs.
- Added Docker Compose worker service.
- Added LICENSE and capstone.yaml.
- Verified API health and dashboard routes.
- Automated tests: 12 passed.
- Commit: 78c2f6c.

Note: Actual email and webhook delivery remain future work.
