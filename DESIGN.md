# Phase 1 — System Design

## Project
Embeddable Widget & Lead-Capture Platform

## Problem
Businesses need a simple way to collect leads from websites they do not control. This platform lets an authenticated owner configure a widget, embed it using one script tag, and safely receive and manage submissions.

## Technology
- Python 3.13
- FastAPI
- PostgreSQL
- SQLAlchemy and Alembic
- Docker Compose
- Pydantic validation
- Pytest
- Plain HTML and JavaScript widget

## Data model

### Tenant
- id: UUID primary key
- name
- email
- password_hash
- created_at

### Widget
- id: UUID primary key
- public_id: unique random identifier
- tenant_id: foreign key to Tenant
- title
- description
- widget_type
- button_text
- fields: JSON
- allowed_origins: JSON
- is_active
- version
- created_at
- updated_at

### Submission
- id: UUID primary key
- widget_id: foreign key to Widget
- tenant_id: foreign key to Tenant
- data: JSON
- visitor_ip_hash
- country
- city
- spam_status
- created_at

### BackgroundJob
- id: UUID primary key
- submission_id: foreign key to Submission
- job_type
- status
- attempts
- last_error
- next_retry_at
- created_at

Indexes:
- Widget.tenant_id
- Widget.public_id
- Submission.widget_id and created_at
- Submission.tenant_id and created_at
- BackgroundJob.status and next_retry_at

## API surface

### Authentication
- POST /api/v1/auth/signup
- POST /api/v1/auth/login

### Owner widget management
- POST /api/v1/widgets
- GET /api/v1/widgets
- GET /api/v1/widgets/{widget_id}
- PATCH /api/v1/widgets/{widget_id}
- DELETE /api/v1/widgets/{widget_id}

### Public delivery
- GET /widget.js?id={public_id}
- GET /assets/widget.v1.js
- GET /api/v1/public/widgets/{public_id}/config

### Public submissions
- OPTIONS /api/v1/public/widgets/{public_id}/submissions
- POST /api/v1/public/widgets/{public_id}/submissions

### Owner dashboard
- GET /api/v1/dashboard/submissions
- GET /api/v1/dashboard/stats
- GET /api/v1/dashboard/widgets/{widget_id}/stats

### Operations
- GET /health

## Architecture

Owner browser
  -> FastAPI authentication
  -> Tenant-isolated widget management
  -> PostgreSQL

Customer website
  -> One-line embed script
  -> Versioned widget JavaScript
  -> Public cached widget configuration

Website visitor
  -> Cross-origin submission endpoint
  -> CORS and Pydantic validation
  -> Rate limit and honeypot
  -> Geo provider A, then provider B
  -> PostgreSQL submission
  -> Background job for notification
  -> Owner dashboard

## Security and resilience
- JWT authentication for owner endpoints.
- Every owner query is scoped to the authenticated tenant.
- Validate all public inputs at the API boundary.
- Limit request body size and field count.
- Configure CORS using each widget's allowed origins.
- Apply rate limits by IP and widget.
- Use a honeypot field for basic spam detection.
- Apply timeouts to both geo providers.
- Geo failure must never prevent submission storage.
- Notification failure must never undo a stored submission.
- Never log secrets or store raw API credentials.
- Use a database-backed job table with retries for background work.

## Caching
- Versioned JavaScript bundle: long-lived immutable cache.
- Public widget config: short-lived cache, approximately 60 seconds.
- Widget updates increment the configuration version.

## Explicit non-goals
- No billing or subscription system.
- No drag-and-drop form builder.
- No real CDN.
- No production hosting requirement.
- No paid geo or email provider.
- No complex analytics platform.

## Acceptance strategy
Prove authentication, tenant isolation, cross-origin loading, valid submission storage, malformed and oversized payload rejection, rate limiting, honeypot rejection, geo fallback, and safe notification failure using reproducible tests.
