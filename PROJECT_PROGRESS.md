# TaskFlow Project Progress

> Record verified facts, not assumptions. Update this file after meaningful work and at phase boundaries.

## Current status
- **Current phase:** Phase 3 — Identity and Authentication
- **Current task:** Task 3.4.3 — Login API endpoint — completed
- **Overall status:** Phase 3 in progress
- **Last updated:** 2026-12-29

## Phase status

| Phase | Name | Status | Evidence / notes |
|---|---|---|---|
| 1 | Foundation and Dev Environment | Completed | Phase 1 completion recorded in project history. |
| 2 | Database Infrastructure | Completed | Database connection and session lifecycle integration checks passed. |
| 3 | Identity and Authentication | In progress | Registration and login API tests passed (19 total in the identity API file); credential-verification integration tests passed (5); unit suite passed (35). Authentication dependencies remain pending. |
| 4 | Tasks Module | Not started | |
| 5 | Projects and Activity | Not started | |
| 6 | Redis and Caching | Not started | |
| 7 | API Versioning | Not started | |
| 8 | OpenTelemetry Observability | Not started | |
| 9 | Production Readiness and Quality | Not started | |

## Completed tasks

- Phase 1 completed.
- Phase 2 completed.
- Database connection integration checks passed.
- Database session cleanup checks passed.
- Phase 3 Identity implementation created:
  - User SQLAlchemy model.
  - Registration request and response schemas.
  - Password hashing utilities.
  - User repository.
  - User service.
  - Identity router.
  - Identity dependencies.
  - Registration endpoint.
- Initial database testing fixtures created.
- Both initial fixture checks confirmed passing.
- Registration API test file verified: 10 passed, 0 failed, 0 skipped.
- Task 3.2 credential verification implemented in `UserService`; focused service/security unit tests passed.
- Task 3.3 PostgreSQL integration tests passed: 5 passed, 0 failed, 0 skipped; each test used the shared rollback-based session fixture.
- Task 3.4.1 added required JWT settings and HS256 access-token helpers; all unit tests and targeted Ruff checks passed.
- Task 3.4.2 added the login application use case and safe result types; all unit tests passed.
- Task 3.4.3 added the public login route and safe request/response schemas; identity API tests passed (19).

## Current task and next action

- **Task ID:** Phase 3 — Task 3.4.3 Login API endpoint — completed
- **Objective:** Expose the existing login application use case through a public v1 Identity endpoint.
- **User action required:** Explicitly direct the next Phase 3 task.
- **Expected result:** Successful login returns the token contract; invalid credentials map to a generic 401; malformed input returns 422.
- **Verification still required:** None for this task. Authentication dependencies remain pending.

## Repository and environment facts

- **Repository:** TaskFlow
- **IDE:** VS Code
- **Git:** Initialized
- **Current branch:** master (last reported)
- **Python version:** To be inspected
- **FastAPI version:** To be inspected
- **uv version:** To be inspected
- **Development environment:** VS Code Dev Container (confirm current configuration)
- **Database:** Existing configured PostgreSQL database is also used for tests.
- **Separate test database:** Not configured; do not introduce one without explicit approval.

## Architecture decisions

| Decision | Choice | Reason |
|---|---|---|
| Architecture | Modular monolith | Maintain clear module boundaries without microservice complexity. |
| Backend | FastAPI | Agreed project technology. |
| Database | PostgreSQL | Agreed relational database. |
| ORM | SQLAlchemy 2.x async | Asynchronous database access. |
| Testing database | Existing configured database | Explicitly agreed testing approach. |
| Authentication | JWT access tokens | Agreed authentication direction. |
| Refresh tokens | Opaque, hashed at rest, rotated and revocable | Security requirement. |
| Password hashing | Argon2id | Documented security direction; inspect actual configured hasher. |
| Access-token signing | HS256 | Current single-deployment modular monolith; configured algorithm is pinned in code. |
| JWT configuration | Explicit environment secret, issuer, audience, and 900-second default lifetime | Fail startup for missing or short key; never provide a code fallback. |
| API documentation | Scalar or Swagger | Interactive API documentation requirement. |

## Packages introduced

| Package | Purpose | Owning layer/module | Version |
|---|---|---|---|
| Existing project dependencies | Refer to pyproject.toml | Multiple | Inspect repository |

Do not infer additional installed packages without inspecting the dependency configuration.

## Files created or changed

| Path | Responsibility / change | Verified? |
|---|---|---|
| Identity module files | User model, schemas, repository, service, security, router, dependencies | Previously inspected |
| `src/taskflow/modules/identity/exceptions.py` | Added credential rejection, invalid stored-hash, and invalid access-token application exceptions | Yes; relevant unit tests passed |
| `src/taskflow/modules/identity/service.py` | Added credential verification and login orchestration returning a safe application result | Yes; unit tests passed |
| `tests/unit/identity/test_service.py` | Added credential-verification and login-use-case tests | Yes; unit tests passed |
| `tests/integration/identity/test_user_service.py` | Added PostgreSQL integration tests for real credential verification | Yes; 5 tests passed using rollback-based session fixture |
| `src/taskflow/core/config.py` | Added required secret and JWT issuer/audience/lifetime settings with validation | Yes; unit configuration tests passed |
| `src/taskflow/modules/identity/security.py` | Added HS256 access-token generation and validation helpers | Yes; unit tests passed |
| `.env.example` | Documented explicit local JWT key and non-secret defaults | Inspected; runtime key remains intentionally blank until generated locally |
| `tests/conftest.py` | Set an explicit test-only JWT key before TaskFlow imports | Yes; full unit suite passed |
| `tests/unit/identity/test_security.py` | Added JWT helper tests and asserted the specific malformed-hash exception | Yes; full unit suite passed |
| `tests/unit/test_config.py` | Added JWT settings validation tests | Yes; full unit suite passed |
| `src/taskflow/modules/identity/schemas.py` | Added login request and response schemas using the safe user summary | Yes; API tests passed |
| `src/taskflow/modules/identity/router.py` | Added public login endpoint and generic invalid-credential HTTP mapping | Yes; API tests passed |
| `tests/api/v1/test_identity.py` | Added login success, validation, generic 401, and unexpected-error API tests | Yes; 19 passed |
| `PROJECT_PROGRESS.md` | Recorded verified Phase 3 task and test results | Yes |
| `tests/conftest.py` | Database fixtures and explicit test-only JWT secret before app imports | Unit suite passed |
| AGENTS.md | Persistent Codex project instructions | Created for Codex migration |
| docs/project/ | Six authoritative project documents | Copied by developer |

## Tests and verification evidence

| Test / check | Result | Evidence |
|---|---|---|
| Database connection integration test | Passed | User-confirmed Phase 2 output |
| Database session cleanup integration test | Passed | User-confirmed Phase 2 output |
| Initial database fixture checks | Passed | User-confirmed |
| `./.venv/bin/pytest -q tests/api/v1/test_identity.py` | Passed: 10 passed, 0 failed, 0 skipped | Mocked service; no PostgreSQL access. |
| `./.venv/bin/pytest -q tests/unit/identity/test_service.py tests/unit/identity/test_security.py` | Passed: 16 passed | Service credential-verification and password-hashing unit tests. |
| `./.venv/bin/pytest -q tests/integration/identity/test_user_service.py` | Passed: 5 passed, 0 failed, 0 skipped | Used the configured PostgreSQL engine and shared outer-transaction rollback fixture; exercised the real repository and service. |
| `./.venv/bin/pytest -q tests/unit` (after Task 3.4.1) | Passed: 32 passed | Includes JWT creation/validation and missing/invalid settings cases; no PostgreSQL tests were selected. |
| `./.venv/bin/pytest -q tests/unit/identity` | Passed: 31 passed | Identity credential, password, JWT, and login service unit tests; no PostgreSQL access. |
| `./.venv/bin/pytest -q tests/unit` | Passed: 35 passed | Full unit directory after Task 3.4.2 changes; no PostgreSQL tests were selected. |
| `./.venv/bin/pytest -q tests/api/v1/test_identity.py` | Passed: 19 passed, 0 failed, 0 skipped | Registration and login API tests; mocked service; no PostgreSQL access. One Starlette/httpx TestClient deprecation warning. |
| Ruff check on Task 3.4.3 files | Passed | `./.venv/bin/ruff check src/taskflow/modules/identity/router.py src/taskflow/modules/identity/schemas.py tests/api/v1/test_identity.py` — all checks passed. |
| Ruff format check on Task 3.4.3 production files | Passed | `./.venv/bin/ruff format --check src/taskflow/modules/identity/router.py src/taskflow/modules/identity/schemas.py` — both files already formatted. |
| Ruff check on Task 3.4.1 files | Passed | `./.venv/bin/ruff check src/taskflow/core/config.py src/taskflow/modules/identity/exceptions.py src/taskflow/modules/identity/security.py tests/conftest.py tests/unit/identity/test_security.py tests/unit/test_config.py` — all checks passed. |
| Ruff format check on Task 3.4.1 files | Passed | `./.venv/bin/ruff format --check src/taskflow/core/config.py src/taskflow/modules/identity/exceptions.py src/taskflow/modules/identity/security.py tests/conftest.py tests/unit/identity/test_security.py tests/unit/test_config.py` — all six files already formatted. |
| Ruff lint on Task 3.2 files | Passed | `./.venv/bin/ruff check src/taskflow/modules/identity/exceptions.py src/taskflow/modules/identity/service.py tests/unit/identity/test_service.py` — all checks passed. |
| Ruff format check on Task 3.2 files | Passed | `./.venv/bin/ruff format --check src/taskflow/modules/identity/exceptions.py src/taskflow/modules/identity/service.py tests/unit/identity/test_service.py` — all three files already formatted. |
| Ruff checks on Task 3.4.2 files | Passed | `ruff check` and `ruff format --check` on `service.py` and `test_service.py`; both passed. |
| Project-wide Ruff checks | Existing failures | `./.venv/bin/ruff check .` reports six violations in migration files; `./.venv/bin/ruff format --check .` reports 13 pre-existing files needing formatting. No unrelated files were changed. |

## Outstanding issues and risks

- Implement and test authentication dependencies in a later Phase 3 task.
- `Settings()` currently fails because local configuration has no `JWT_SECRET_KEY`; add a locally generated key to `.env` before starting the application. The check did not display the secret value.
- Continue Phase 3 authentication and authorization implementation according to the roadmap.
- Resolve existing project-wide Ruff findings and verify authentication dependency behavior, refresh-token lifecycle, authorization, and revocation before completing Phase 3.

## Concepts learned

- FastAPI database dependency injection.
- Asynchronous SQLAlchemy session lifecycle.
- Database testing fixtures.
- Authentication and authorization fundamentals (learning in progress).

## Next phase prerequisites

Phase 3 must satisfy its documented exit criteria before Phase 4 begins.
