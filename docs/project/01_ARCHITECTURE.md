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

For learning, implement authentication with JWT access tokens and opaque, server-managed refresh-token sessions.

### Access tokens

- Use short-lived signed JWT access tokens. TaskFlow's current implementation uses HS256 and a 15-minute lifetime.
- Validate the signature, pinned/allowed algorithm, expiry, issuer, audience, and required claims.
- The access token is returned in the login/refresh JSON response and is sent by clients as a Bearer token.
- Access tokens are not immediately revoked when a refresh-token session is revoked. With the current 15-minute lifetime, an already-issued access token may remain usable until it expires, subject to the application's normal current-user checks.

### Refresh-token sessions

- Generate a high-entropy, cryptographically random opaque refresh token. Do not make refresh tokens JWTs.
- Persist only a SHA-256 hash of the token in PostgreSQL. Never persist or log the raw token.
- Each successful login creates an independent refresh-token session (token family), allowing a user to have separate sessions on multiple devices.
- A refresh-token family has a **30-day absolute lifetime** measured from the initial login. Rotation does not extend this expiry; there is no sliding lifetime.
- Rotate the refresh token on every successful refresh. Revoke the presented token and create its successor in the same database transaction.
- Store a family identifier so all tokens belonging to one device session can be revoked together.
- If a previously rotated token is presented again, treat it as possible token reuse/theft and revoke the entire token family.
- Logout revokes the current device's token family. Logout-all revokes every refresh-token family belonging to the user.
- Refresh must fail for expired or revoked tokens and for inactive users.
- PostgreSQL is the source of truth for refresh-token state; Redis is not required for correctness.

### Refresh-token persistence and transaction rules

The Identity module owns refresh-token persistence and lifecycle rules. The persistence model should capture, at minimum, the token ID, user ID, family ID, unique token hash, creation time, absolute expiry, revocation time, and successor-token relationship. Optional IP and user-agent metadata may help users identify sessions, but must not be treated as trusted identity factors.

The application/use-case layer owns transaction boundaries. Rotation must be atomic and concurrency-safe: lock or otherwise serialize access to the presented token, validate its state, revoke it, create exactly one successor, and commit these changes together. Concurrent requests must not both successfully rotate the same token. Reuse detection must revoke the affected family.

Repositories perform persistence operations and must not silently commit individual operations when the application use case needs an atomic transaction. Use Alembic for schema evolution.

### Browser cookie delivery and CSRF

- For browser clients, deliver the raw refresh token only in a cookie; do not include it in the JSON response.
- Set the cookie with `HttpOnly` and `Secure`. Use `SameSite=Strict` as the default where the frontend/API deployment topology supports it; choose a compatible value deliberately if cross-site deployment requires one.
- Restrict the cookie `Path` to the Identity authentication endpoints. Omit the `Domain` attribute unless the deployment topology requires it.
- Set the cookie lifetime no later than the refresh-token family's remaining absolute lifetime.
- Clear the cookie on logout using matching cookie attributes.
- Because browsers automatically attach cookies, refresh and logout operations must have an explicit CSRF protection strategy. SameSite is defense-in-depth, not a substitute for evaluating the complete CSRF threat model.
- Configure HTTPS and CORS deliberately for the deployed frontend/API origins.
- A future non-browser client (for example, a mobile application) may use a separately defined JSON-based refresh-token transport without changing the underlying token-family lifecycle.

### Authentication and authorization

- Never log credentials, access tokens, refresh tokens, password hashes, or secrets.
- Separate authentication (who is calling?) from authorization (what may they do?).
- Check resource ownership and project/tenant membership, not only broad roles.
- Use least privilege and deny access by default for protected operations.

## 8. Failure and quality principles

- Centralize consistent HTTP exception mapping without hiding useful error context.
- Validate untrusted input at the boundary; enforce business invariants in the application/domain layer too.
- Use timeouts for external calls and handle dependency failures deliberately.
- Redis is an optimization, not the source of truth. The app should have a documented behavior when cache is unavailable.
- Do not cache sensitive user-specific data without an explicit keying, authorization, expiry, and invalidation design.
- Write unit tests for business rules, integration tests for database/cache behavior, and API tests for HTTP/security contracts.
- Prefer structured logs and trace correlation; never use high-cardinality identifiers as metric labels.
