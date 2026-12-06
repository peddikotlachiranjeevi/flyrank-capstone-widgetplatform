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
