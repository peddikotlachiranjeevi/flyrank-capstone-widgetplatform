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
