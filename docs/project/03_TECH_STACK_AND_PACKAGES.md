# TaskFlow Technology Stack and Package Guide

## 1. Technology decisions

| Concern | Choice | Notes |
|---|---|---|
| Language/framework | Python + FastAPI | Async-capable API framework |
| Database | PostgreSQL | Primary source of truth |
| ORM | SQLAlchemy 2.x async | Persistence mapping and query construction |
| Driver | asyncpg | Async PostgreSQL driver used by SQLAlchemy |
| Migrations | Alembic | Version-controlled schema changes |
| API validation | Pydantic v2 | Request/response validation and serialization |
| Settings | pydantic-settings | Typed configuration from environment/secrets |
| Password hashing | pwdlib with Argon2 | Password hashing; never store plaintext |
| JWT | PyJWT | Signed access-token creation/verification |
| Refresh tokens | Opaque random token, hashed at rest | Rotate/revoke server-side; not required to be JWT |
| Cache | Redis via redis-py | Cache and, if justified, rate-limit storage |
| Test framework | pytest | Unit/integration/API tests |
| Async tests | pytest-asyncio | Async test execution |
| HTTP tests | HTTPX | Async client for API tests |
| Package manager | uv | Dependency and environment management |
| Lint/format | Ruff | Fast linting and formatting |
| Type checking | mypy | Static type analysis |
| Containers | Docker + Compose | Repeatable local infrastructure |
| Telemetry | OpenTelemetry | Vendor-neutral instrumentation and OTLP transport |

Pin mutually compatible versions during the phase in which each dependency is introduced. Do not install every dependency on day one. Keep runtime and development/test dependencies separated in `pyproject.toml` where practical.

## 2. Mandatory explanation for every new dependency

Before recommending installation, always state:

1. **Description** — what the package is and its purpose.
2. **Why we use it** — why TaskFlow needs it.
3. **How it helps** — the feature/problem it addresses.
4. **Where we use it** — the owning module or layer.
5. **Official documentation** — link to authoritative docs.

Do this for optional dependencies too. Explain transitive dependencies when they materially affect setup or security. Avoid adding packages without a clear need.

## 3. Package guide

The following is the planned package set. Introduce packages phase by phase, after explaining them. Verify current package names, supported Python versions, and compatibility at implementation time.

### Application and configuration

- **FastAPI** — Description: ASGI web framework. Why: provides routing, validation integration, dependency injection, OpenAPI, and request handling. How: hosts TaskFlow HTTP endpoints. Where: API/application composition. Docs: https://fastapi.tiangolo.com/
- **Uvicorn** — Description: ASGI server. Why: FastAPI needs an ASGI server process to serve HTTP. How: runs the application locally and in containers, including development reload. Where: runtime/Dev Container command. Docs: https://www.uvicorn.org/
- **Pydantic** — Description: typed data validation and serialization. Why: API inputs/outputs need explicit contracts. How: validates request data and serializes response models. Where: module `schemas.py` files. Docs: https://docs.pydantic.dev/
- **pydantic-settings** — Description: settings management built around Pydantic. Why: configuration must come from environment/secrets rather than hard-coded values. How: parses and validates application settings. Where: `core/config.py`. Docs: https://docs.pydantic.dev/latest/concepts/pydantic_settings/

### Database

- **SQLAlchemy** — Description: SQL toolkit and ORM. Why: central, maintainable PostgreSQL access is required. How: maps entities, builds queries, manages relationships and async sessions/transactions. Where: `db/` and module persistence/repository code. Docs: https://docs.sqlalchemy.org/en/20/
- **asyncpg** — Description: asynchronous PostgreSQL driver. Why: SQLAlchemy async PostgreSQL access needs an async driver. How: performs database network I/O without blocking the event loop. Where: SQLAlchemy connection URL/driver. Docs: https://github.com/MagicStack/asyncpg
- **Alembic** — Description: SQLAlchemy database migration tool. Why: database schema changes must be repeatable and versioned. How: generates and applies migration revisions. Where: root `migrations/` and `alembic.ini`. Docs: https://alembic.sqlalchemy.org/

### Security

- **PyJWT** — Description: JWT encoding and decoding library. Why: TaskFlow uses signed access tokens. How: creates tokens and validates their signatures/claims; validation must pin allowed algorithms and check expiry, issuer and audience as configured. Where: Identity/security services. Docs: https://pyjwt.readthedocs.io/
- **pwdlib** — Description: password-hashing helper library. Why: passwords must be stored using a slow, modern password hash rather than reversible encryption or plaintext. How: hashes and verifies passwords with Argon2. Where: Identity module. Docs: https://frankie567.github.io/pwdlib/

### Cache

- **redis (redis-py)** — Description: official Python Redis client. Why: TaskFlow may cache expensive/read-heavy data and implement shared rate limits. How: provides async Redis commands and connection pooling. Where: `infrastructure/cache/` and consuming services. Docs: https://redis.readthedocs.io/

### Testing and quality

- **pytest** — Description: Python test framework. Why: automate correctness checks. How: runs unit, integration and API tests with fixtures. Where: `tests/`. Docs: https://docs.pytest.org/
- **pytest-asyncio** — Description: pytest support for async tests. Why: async services and database operations need async tests. How: executes `async def` tests with event-loop support. Where: `tests/`. Docs: https://pytest-asyncio.readthedocs.io/
- **HTTPX** — Description: HTTP client with async support. Why: API behavior needs realistic request/response tests. How: calls the ASGI application in tests and can also call external HTTP services. Where: API tests. Docs: https://www.python-httpx.org/
- **pytest-cov** (optional) — Description: coverage plugin for pytest. Why: understand which code tests exercise. How: reports line/branch coverage; coverage percentage alone does not prove quality. Where: test tooling. Docs: https://pytest-cov.readthedocs.io/
- **Ruff** — Description: Python linter and formatter. Why: consistent style and detection of common problems. How: lint/format checks in local workflow and CI. Where: development tooling. Docs: https://docs.astral.sh/ruff/
- **mypy** — Description: static type checker. Why: catch some type inconsistencies before runtime. How: checks annotated code. Where: development tooling/CI. Docs: https://mypy.readthedocs.io/
- **uv** — Description: Python package/project/environment manager. Why: reproducible dependency management. How: manages project dependencies and lockfile. Where: repository tooling. Docs: https://docs.astral.sh/uv/

### Observability (introduce in Phase 8)

- **OpenTelemetry API/SDK** — Description: vendor-neutral telemetry APIs and SDK. Why: instrument application behavior without tying code to one backend. How: creates/exports traces, metrics, and logs where supported. Where: `infrastructure/observability/` and app bootstrap. Docs: https://opentelemetry.io/docs/languages/python/
- **OpenTelemetry Python instrumentations/exporters** — Description: libraries that instrument frameworks/drivers and export telemetry using OTLP. Why: capture HTTP/database behavior and send it to the Collector. How: creates spans/metrics and exports signals. Where: app startup and telemetry configuration. Docs: https://opentelemetry.io/docs/languages/python/instrumentation/
- **OpenTelemetry Collector** — Description: separate telemetry receiver/processor/exporter service. Why: decouple the app from telemetry backends. How: receives OTLP, batches/processes signals, and exports to configured backends. Where: Docker Compose and `observability/otel-collector-config.yaml`. Docs: https://opentelemetry.io/docs/collector/
- **Prometheus** — Description: metrics monitoring and time-series database. Why: store/query application and infrastructure metrics. How: scrapes a Collector or application metrics endpoint. Where: observability Compose/config. Docs: https://prometheus.io/docs/
- **Grafana Tempo** — Description: distributed tracing backend. Why: retain and query trace data. How: accepts trace telemetry and lets Grafana explore traces. Where: observability infrastructure. Docs: https://grafana.com/docs/tempo/latest/
- **Grafana Loki** — Description: log aggregation system. Why: centralize application/container logs. How: ingests and queries structured logs; correlate logs with trace IDs. Where: observability infrastructure. Docs: https://grafana.com/docs/loki/latest/
- **Grafana** — Description: visualization and alerting platform. Why: one interface for logs, metrics, and traces. How: dashboards, Explore views, and alerts. Where: observability infrastructure. Docs: https://grafana.com/docs/grafana/latest/

## 4. Recommended observability flow

```text
FastAPI application
  └─ OpenTelemetry SDK / instrumentation
       └─ OTLP
            └─ OpenTelemetry Collector
                 ├─ metrics -> Prometheus
                 ├─ traces  -> Tempo
                 └─ logs    -> Loki (using a configured OTLP/log pipeline)
                         
Grafana -> query and correlate metrics, traces, and logs
```

Prometheus, Tempo, and Loki are backends; Grafana visualizes them; the Collector receives/processes/exports telemetry. OpenTelemetry is instrumentation and transport, not a storage/dashboard product. Configuration details and supported receiver/exporter protocols must be verified when Phase 8 begins.

Capture initially:

- HTTP request count, duration, and status/error rates.
- Database query duration, pool usage, and connection errors where available.
- Redis latency, connection errors, and cache hit/miss counts where explicitly instrumented.
- Application exceptions and structured operational logs.
- Traces spanning HTTP request -> application service -> database/Redis calls.
- A small number of business counters, such as tasks created/completed, without user/task IDs as metric labels.

Use trace IDs in logs for correlation. Never log passwords, tokens, secrets, or sensitive personal data. Avoid high-cardinality metric labels such as user IDs, task IDs, emails, and raw URLs.

## 5. Development observability stack

Run observability services in Docker Compose. A transparent learning setup may use separate `otel-collector`, `prometheus`, `tempo`, `loki`, and `grafana` services. This makes each component's responsibility visible. A pre-bundled Grafana OpenTelemetry/LGTM development image is also an option, but explain what it includes and what it abstracts before choosing it. Development defaults are not production security settings.
