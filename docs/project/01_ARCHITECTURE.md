# TaskFlow Architecture

## 1. Architectural style

TaskFlow is a **modular monolith**: one deployable FastAPI application, organized into business modules with explicit boundaries. Modules initially share one PostgreSQL database and one deployment unit, but must not freely depend on each other's internal implementation.

Choose this style to keep deployment and operations straightforward while building maintainable boundaries. Do not split into microservices merely because there are multiple modules.

## 2. Initial business modules

| Module | Owns |
|---|---|
| Identity | User registration, credentials, authentication, profile and identity-facing queries |
| Tasks | Task lifecycle, status, priority, due dates, ownership and assignment rules |
| Projects | Projects, membership and project-level organization |
| Activity | Task/project activity history and audit-oriented events |
| Notifications | Reminders and outbound notifications; introduced later |

Each module owns its business rules and the code that implements them. A module may expose a public application-level interface for other modules to use.

## 3. Layer responsibilities

Use the lightest structure that keeps responsibilities clear:

- **API/router layer:** HTTP concerns only: paths, request/response schemas, status codes, authentication dependencies, and mapping application results to HTTP responses.
- **Application/service layer:** Coordinates use cases, authorization/business workflows, repository calls, and transaction boundaries.
- **Domain logic:** Business rules and invariants that should not depend on FastAPI, SQLAlchemy, Redis, or HTTP.
- **Repository abstraction:** Defines the persistence operations a use case needs. Introduce interfaces/protocols when they provide useful decoupling or testability; avoid abstraction for its own sake.
- **Infrastructure/persistence:** SQLAlchemy implementations, database sessions, Redis clients, external integrations, and telemetry exporters.
- **Schemas/contracts:** Pydantic models for request, response, and validation contracts. Keep these separate from SQLAlchemy ORM models.

### Dependency direction

Prefer dependencies pointing inward:

`API -> application/use cases -> domain rules`

Infrastructure implements interfaces required by inner layers and is wired at the application composition boundary. Domain code must not import FastAPI, SQLAlchemy, Redis, or infrastructure modules.

## 4. Module boundaries

1. A module must not query or mutate another module's private tables/repositories directly.
2. Cross-module work uses an explicit public interface, application service, or documented event/contract.
3. Avoid circular imports and circular module dependencies.
4. Put shared code in `shared/` only when it is genuinely cross-cutting and has a clear owner; do not create a miscellaneous `utils` dumping ground.
5. A module's internal implementation may evolve without forcing unrelated modules to change.
6. Keep authorization close to the use case and resource being protected. Authentication alone does not prove that a user owns a task or belongs to a project.

## 5. API composition and versioning

API versions are **external contracts**, not business modules. `api/v1/router.py` composes the routers exposed by modules for the v1 HTTP surface. Later, v2 can have different request/response contracts while reusing the same application use cases where business behavior is unchanged.

Start with URL versioning (`/api/v1/...`). A compatible additive endpoint or optional response field does not automatically require v2. Use a new major API version for breaking contract changes, and document deprecation/migration policy.

Public versus protected access must be explicit. Keep registration/login/health or intentionally public reads unauthenticated. Apply authentication dependencies to protected router groups or endpoints, and apply authorization/ownership checks to individual operations. Avoid a global authentication dependency that accidentally protects public routes or a router arrangement that accidentally leaves private routes open.

## 6. Database and transaction rules

- Use SQLAlchemy 2.x async APIs with `AsyncSession` and asyncpg.
- Manage a session with a bounded lifetime, typically one request/use case scope; never share one session concurrently across unrelated tasks.
- Keep transaction boundaries explicit at the application/use-case level. A use case that changes multiple records should commit or roll back as one unit when atomicity is required.
- Repositories perform persistence work; they should not silently commit every individual operation when a larger use case needs a single transaction.
- Use Alembic migrations for schema evolution. Do not rely on `create_all()` as the production migration strategy.
- Register/import all ORM model metadata correctly for Alembic autogeneration.

## 7. Authentication and authorization direction

For learning, implement authentication with JWT access tokens. Recommended starting design:

- Short-lived signed JWT access token.
- High-entropy opaque refresh token, stored server-side as a hash, with rotation and revocation. Discuss alternatives before implementation.
- Password hashing with Argon2id via a maintained password-hashing library.
- Validate signature, allowed algorithm, expiry, issuer and audience as applicable.
- Never log credentials, access tokens, refresh tokens, password hashes, or secrets.
- Separate authentication (who is calling?) from authorization (what may they do?).
- Check resource ownership and project/tenant membership, not only broad roles.

Use least privilege and deny access by default for protected operations.

## 8. Failure and quality principles

- Centralize consistent HTTP exception mapping without hiding useful error context.
- Validate untrusted input at the boundary; enforce business invariants in the application/domain layer too.
- Use timeouts for external calls and handle dependency failures deliberately.
- Redis is an optimization, not the source of truth. The app should have a documented behavior when cache is unavailable.
- Do not cache sensitive user-specific data without an explicit keying, authorization, expiry, and invalidation design.
- Write unit tests for business rules, integration tests for database/cache behavior, and API tests for HTTP/security contracts.
- Prefer structured logs and trace correlation; never use high-cardinality identifiers as metric labels.
