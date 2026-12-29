# TaskFlow Project Progress

> Record verified facts, not assumptions. Update this file after meaningful work and at phase boundaries.

## Current status
- **Current phase:** Phase 3 — Identity and Authentication
- **Current task:** Task 3.3 — PostgreSQL credential-verification integration tests — completed
- **Overall status:** Phase 3 in progress
- **Last updated:** 2026-12-29

## Phase status

| Phase | Name | Status | Evidence / notes |
|---|---|---|---|
| 1 | Foundation and Dev Environment | Completed | Phase 1 completion recorded in project history. |
| 2 | Database Infrastructure | Completed | Database connection and session lifecycle integration checks passed. |
| 3 | Identity and Authentication | In progress | Registration API tests passed (10); credential-verification unit tests passed (16); PostgreSQL credential-verification integration tests passed (5). Login API and token work remain pending. |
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

## Current task and next action

- **Task ID:** Phase 3 — Task 3.3 PostgreSQL credential-verification integration tests — completed
- **Objective:** Exercise the real `UserService` and `UserRepository` with PostgreSQL for credential verification.
- **User action required:** Explicitly direct the next Phase 3 task.
- **Expected result:** Correct credentials, wrong password, unknown email, inactive user, and email normalization are covered against persisted users.
- **Verification still required:** None for Task 3.3. Login API and JWT work remain pending.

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
| `src/taskflow/modules/identity/exceptions.py` | Added credential rejection and invalid stored-hash application exceptions | Yes; covered by service unit tests |
| `src/taskflow/modules/identity/service.py` | Added read-only credential verification, normalization, dummy-hash work, and worker-thread password verification | Yes; unit tests passed |
| `tests/unit/identity/test_service.py` | Added focused credential-verification tests | Yes; unit tests passed |
| `tests/integration/identity/test_user_service.py` | Added PostgreSQL integration tests for real credential verification | Yes; 5 tests passed using rollback-based session fixture |
| `PROJECT_PROGRESS.md` | Recorded Task 3.2 scope and observed verification results | Yes |
| tests/conftest.py | Database testing fixtures | Initial checks passed |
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
| Ruff lint on Task 3.2 files | Passed | `./.venv/bin/ruff check src/taskflow/modules/identity/exceptions.py src/taskflow/modules/identity/service.py tests/unit/identity/test_service.py` — all checks passed. |
| Ruff format check on Task 3.2 files | Passed | `./.venv/bin/ruff format --check src/taskflow/modules/identity/exceptions.py src/taskflow/modules/identity/service.py tests/unit/identity/test_service.py` — all three files already formatted. |

## Outstanding issues and risks

- Implement and test the login API and JWT issuance in later Phase 3 tasks.
- Continue Phase 3 authentication and authorization implementation according to the roadmap.
- Verify refresh-token lifecycle, JWT validation, authorization, and revocation before completing Phase 3.

## Concepts learned

- FastAPI database dependency injection.
- Asynchronous SQLAlchemy session lifecycle.
- Database testing fixtures.
- Authentication and authorization fundamentals (learning in progress).

## Next phase prerequisites

Phase 3 must satisfy its documented exit criteria before Phase 4 begins.
