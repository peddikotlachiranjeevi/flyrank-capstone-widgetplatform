# Embeddable Widget & Lead-Capture Platform

A backend platform for creating embeddable signup and contact widgets. Customers install a widget using one script tag. Visitor submissions are validated, spam-filtered, enriched where possible, stored, and exposed through a tenant-isolated dashboard API.

## Status
Phase 1 — system design.

## Technology
Python, FastAPI, PostgreSQL, Docker Compose, SQLAlchemy, Pydantic, and plain JavaScript.

## Architecture
See [DESIGN.md](DESIGN.md) for the data model, API contracts, request flows, security decisions, and non-goals.

## Local setup
The Docker Compose setup and seed command will be documented here when the application scaffold is implemented.

## Environment
Copy `.env.example` to `.env` and use local development-only values. Never commit `.env` or real credentials.

## Evidence
See [EVIDENCE.md](EVIDENCE.md) for acceptance-test evidence.

## AI usage
See [BUILDLOG.md](BUILDLOG.md) for an honest record of AI assistance, corrections, and engineering decisions.

## Limitations
This is an educational capstone. The initial scope targets local development and deterministic tests, not a production multi-region service.

## Public widget delivery (Phase 3 in progress)

- `GET /widget.js?id={public_id}` returns the lightweight embed bootstrap.
- `GET /assets/widget.v1.js` serves the immutable, versioned browser bundle.
- `GET /api/v1/public/widgets/{public_id}/config` returns a short-lived cached configuration with an ETag.
- `OPTIONS` and `POST /api/v1/public/widgets/{public_id}/submissions` implement allowlisted cross-origin preflight and lead capture.
- Public submissions enforce configured field rules, a 16 KiB body limit, an in-process per-IP/per-widget fixed-window rate limit, and a honeypot.
- Geolocation tries ip-api.com and then ipapi.co. Local/private IPs and provider failures simply produce no geo values.
- A notification job is recorded and the console notification is executed as a failure-isolated background task.

Rate-limit caveat: the current fixed-window counter is process-local for this single-process learning deployment. A multi-instance production deployment should use a shared store such as Redis.

A plain second-origin demo page can be served with `python -m http.server 5500` from the `demo-site` directory from the repository root after replacing the placeholder widget ID in `demo-site/index.html`.
## Phase 4 — Dashboard and Background Worker

- Added authenticated dashboard summary API.
- Added tenant-scoped submission listing API.
- Added a Docker background worker.
- Added background job processing and retry handling.
- Added project LICENSE and capstone.yaml.

### Dashboard endpoints
- GET /api/v1/dashboard/summary
- GET /api/v1/dashboard/submissions

### Verification
- Automated tests: 12 passed.
- API health endpoint: passed.
- PostgreSQL Docker container: healthy.
- Customer contact form submission: verified.

### Notification limitation
Background jobs currently use console notification processing. Actual SMTP email and webhook delivery are not implemented.
