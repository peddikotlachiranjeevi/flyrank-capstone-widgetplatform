# Acceptance Evidence

Status: Phase 1 — pending implementation.

| Requirement | Evidence | Status |
|---|---|---|
| Authenticated widget CRUD | Test output to be added | Pending |
| Tenant isolation | Cross-tenant test to be added | Pending |
| One-line embed snippet | Browser proof to be added | Pending |
| Cached widget config and versioned JS | Header proof to be added | Pending |
| Cross-origin submission and OPTIONS | curl/browser proof to be added | Pending |
| Invalid and oversized payload rejection | Test output to be added | Pending |
| Rate limiting returns 429 | Burst-test output to be added | Pending |
| Honeypot blocks spam | Test output to be added | Pending |
| Geo provider fallback | Deterministic mock test to be added | Pending |
| All geo providers down still stores | Test output to be added | Pending |
| Notification failure does not undo storage | Worker test to be added | Pending |
| Dashboard stats and submissions | API test output to be added | Pending |

## Phase 2 — Owner authentication and widget CRUD
| Requirement | Evidence | Status |
|---|---|---|
| Signup and login | `test_signup_login_and_widget_crud_are_tenant_isolated` | Passed |
| Unauthorized widget access rejected | Pytest authentication test | Passed |
| Tenant A cannot list tenant B widgets | Cross-tenant pytest assertion | Passed |
| Tenant A cannot read or update tenant B widget | Cross-tenant pytest assertions | Passed |
| Widget CRUD | Pytest create, list, update, delete assertions | Passed |
| Signup and widget input validation | Two pytest validation tests | Passed |
| PostgreSQL readiness | `GET /ready` returned `ready / connected` | Passed |

## Phase 3 â€” Public delivery and submission (pending local verification)
| Requirement | Evidence | Status |
|---|---|---|
| One-line embed bootstrap | `GET /widget.js?id=...` test | Pending |
| Versioned bundle and cache headers | `GET /assets/widget.v1.js` test | Pending |
| Cached public config and ETag | config 200/304 test | Pending |
| CORS preflight and cross-origin submission | OPTIONS + POST test | Pending |
| Disallowed origins rejected | origin allowlist test | Pending |
| Invalid and oversized payloads rejected | validation + 413 tests | Pending |
| Rate limit returns 429 | burst test | Pending |
| Honeypot blocks bot submission | honeypot 202 test | Pending |
| Geo provider A â†’ B fallback and total failure | deterministic async provider test | Pending |
| Notification failure does not break storage response | failure-injection test | Pending |

## Phase 4 Verification Evidence

| Verification | Result |
|---|---|
| API health endpoint | Passed |
| Dashboard summary route | Registered |
| Dashboard submissions route | Registered |
| PostgreSQL container | Healthy |
| Background worker | Previously verified processing a job |
| Automated tests | 12 passed |
| GitHub commit | 78c2f6c |

Notification delivery through real SMTP or webhook providers has not been verified and remains incomplete.
