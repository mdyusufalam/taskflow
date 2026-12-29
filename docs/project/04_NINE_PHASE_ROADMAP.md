# TaskFlow — Nine-Phase Roadmap

Work sequentially. The mentor must start each phase only when I use `start phase <number>`. Within a phase, complete one small task at a time and wait for my implementation and verification before continuing.

## Phase 1 — Foundation and Dev Environment

**Scope**
- Initialize Git and a Python `src`-layout project.
- Understand `pyproject.toml`, uv, virtual environments, and dependency groups.
- Create the VS Code Dev Container and Docker Compose setup.
- Run a development container with hot reload.
- Add PostgreSQL and Redis services with volumes and health checks.
- Add observability services in a development-friendly Compose setup.
- Create the FastAPI application entry point, minimal settings, and `/health` endpoint.
- Verify container DNS/networking and service health.

**Deliverable:** VS Code attaches to a working Dev Container; FastAPI starts; `/health` responds; infrastructure services are healthy and reachable by Compose service name.

**Exit checks:** app startup verified; health endpoint tested; `docker compose ps` and relevant logs reviewed; environment files/secrets are not committed.

## Phase 2 — Database Infrastructure

**Scope**
- Explain ORM, SQLAlchemy 2.x, async engine, asyncpg, `AsyncSession`, connection pooling, and dependency lifetimes.
- Configure engine/session factory and a FastAPI session dependency.
- Define declarative base and model metadata.
- Introduce Alembic and configure metadata imports.
- Create and apply a first migration.
- Design repository responsibilities and where interfaces are useful.
- Learn explicit transaction boundaries, commit, rollback, and failure handling.

**Deliverable:** FastAPI can safely use PostgreSQL through SQLAlchemy async sessions; schema is managed by Alembic.

**Exit checks:** migration can be generated/applied; a database integration test passes; session cleanup and rollback behavior are understood and tested.

## Phase 3 — Identity and Authentication

**Scope**
- Design the Identity module and user model.
- Implement registration and password hashing with Argon2.
- Implement login and signed JWT access tokens.
- Design refresh-token rotation/revocation; discuss why an opaque, hashed-at-rest refresh token is a sensible option.
- Validate token signature, algorithm, expiry, issuer/audience as configured.
- Build public and protected endpoints/dependency groups.
- Explain authentication vs authorization; add role/permission and user identity dependencies.
- Test invalid, expired, missing, and valid credentials, logout/revocation, and access control.

**Deliverable:** secure, tested registration/login and protected API behavior.

**Exit checks:** passwords are never stored in plaintext; protected endpoint rejects unauthenticated requests; authorization and revocation cases are tested.

## Phase 4 — Tasks Module

**Scope**
- Define task behavior, invariants, status/priority, due dates, ownership, and API contracts.
- Add separate SQLAlchemy models and Pydantic schemas.
- Implement repository/persistence operations and application use cases.
- Add CRUD endpoints and appropriate HTTP status codes.
- Add filtering, sorting, pagination, and search.
- Enforce ownership and authorization.
- Test domain rules, persistence, API validation, errors, and transaction behavior.

**Deliverable:** complete task-management API with clear module/layer separation.

**Exit checks:** CRUD and query features work; authorization prevents access to another user's task; unit, integration, and API tests pass.

## Phase 5 — Projects and Activity

**Scope**
- Add projects and project membership.
- Associate tasks with projects and implement assignment rules.
- Add activity history/audit-oriented records.
- Define public module contracts and cross-module use cases.
- Prevent direct access to another module's private repositories/tables.
- Decide transaction behavior for multi-module operations.
- Add tests for membership, assignments, history, and boundary behavior.

**Deliverable:** Tasks, Projects, and Activity cooperate through explicit contracts.

**Exit checks:** cross-module workflows work; authorization checks membership/ownership; module dependency direction is reviewed.

## Phase 6 — Redis and Caching

**Scope**
- Add async Redis client and application lifespan management.
- Explain cache-aside, TTL, key design, invalidation, consistency, and cache stampede risks.
- Select an appropriate read path to cache and justify it.
- Implement cache hit/miss behavior and invalidation after writes.
- Decide graceful behavior if Redis is unavailable.
- Consider rate limiting only after the core cache design is understood.
- Test cache hit, miss, expiry, invalidation, and Redis failure.

**Deliverable:** Redis integration with a documented and tested cache policy.

**Exit checks:** stale data is handled according to policy; cache failure does not incorrectly become a source-of-truth failure; tests cover key paths.

## Phase 7 — API Versioning

**Scope**
- Explain API compatibility and versioning strategies.
- Implement URL versioning (`/api/v1`, `/api/v2`).
- Keep version-specific HTTP schemas/routes separate from reusable business use cases.
- Introduce a realistic breaking contract change in v2.
- Keep v1 functioning while v2 is introduced.
- Define deprecation communication and retirement policy.
- Test both versions' request/response contracts and compatibility expectations.

**Deliverable:** v1 and v2 coexist without needless business-logic duplication.

**Exit checks:** both versions are reachable and return their documented contracts; v1 behavior remains stable.

## Phase 8 — OpenTelemetry Observability

**Scope**
- Explain logs, metrics, traces, spans, context propagation, and correlation.
- Add OpenTelemetry API/SDK and appropriate FastAPI/SQLAlchemy/Redis instrumentation.
- Configure OTLP export to an OpenTelemetry Collector.
- Add structured application logs and trace/span IDs.
- Configure metrics, tracing, and log pipelines to Prometheus, Tempo, and Loki (or an agreed compatible backend).
- Connect all data sources in Grafana.
- Build basic dashboards and useful alerts.
- Instrument HTTP/database/cache behavior and a few low-cardinality business counters.
- Apply privacy and cardinality rules.

**Deliverable:** a request can be investigated across correlated logs, metrics, and traces in Grafana.

**Exit checks:** test requests produce telemetry; a trace can be found; logs correlate through trace ID; dashboards display relevant metrics; secrets and personal data are not leaked.

## Phase 9 — Production Readiness and Quality

**Scope**
- Review module boundaries, API contracts, security, and configuration.
- Improve unit/integration/API coverage.
- Add Ruff and mypy checks to local workflow and CI.
- Build a production-oriented Docker image (non-root user, minimal runtime, pinned dependencies, appropriate health checks).
- Separate development and production configuration.
- Handle secrets safely; configure CORS, timeouts, graceful shutdown, and resource limits.
- Review database pool sizing, migrations, backup/recovery, and readiness/liveness behavior.
- Run performance/load tests and investigate bottlenecks using telemetry.
- Document build, deploy, operate, and recover procedures.

**Deliverable:** a production-oriented, documented, tested, observable containerized application.

**Exit checks:** automated checks pass; image builds and runs; security and operations checklist is reviewed; remaining limitations are documented. Do not claim production certification or security without appropriate review/testing.

## Phase completion record

At the end of each phase, record: tasks completed, files created/changed, concepts learned, architectural decisions, packages introduced and their purposes, commands/tests and actual results, open issues, and next-phase prerequisites. Update `PROJECT_PROGRESS.md`.
