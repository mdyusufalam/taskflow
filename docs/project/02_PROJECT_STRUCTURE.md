# TaskFlow Proposed Project Structure

This structure is a target direction, not a checklist to create immediately. Add a directory or file only when a phase needs it. Keep the project in a Python `src` layout.

```text
taskflow/
├── .devcontainer/
│   ├── devcontainer.json
│   └── Dockerfile
├── src/
│   └── taskflow/
│       ├── __init__.py
│       ├── main.py                       # Create/configure FastAPI app
│       ├── api/
│       │   ├── __init__.py
│       │   └── v1/
│       │       └── router.py             # Compose v1 module routers
│       ├── core/
│       │   ├── config.py                 # Typed settings and env configuration
│       │   ├── security.py               # Shared token/password security primitives
│       │   ├── exceptions.py             # Application exception mapping
│       │   ├── logging.py                # Structured logging setup
│       │   └── middleware.py             # Cross-cutting HTTP middleware
│       ├── db/
│       │   ├── base.py                   # SQLAlchemy declarative base/metadata
│       │   └── session.py                # Engine, session factory, lifecycle
│       ├── infrastructure/
│       │   ├── cache/
│       │   │   └── redis.py              # Redis client and lifecycle
│       │   └── observability/
│       │       └── telemetry.py          # OpenTelemetry setup/instrumentation
│       ├── modules/
│       │   ├── identity/
│       │   │   ├── router.py
│       │   │   ├── schemas.py
│       │   │   ├── models.py
│       │   │   ├── repository.py
│       │   │   ├── service.py
│       │   │   ├── dependencies.py
│       │   │   └── exceptions.py
│       │   ├── tasks/
│       │   │   ├── router.py
│       │   │   ├── schemas.py
│       │   │   ├── models.py
│       │   │   ├── repository.py
│       │   │   ├── service.py
│       │   │   └── exceptions.py
│       │   ├── projects/                 # Add when Phase 5 begins
│       │   ├── activity/                 # Add when Phase 5 begins
│       │   └── notifications/            # Add when its scope is introduced
│       └── shared/
│           ├── pagination.py
│           └── responses.py
├── migrations/                           # Alembic environment and revisions
├── tests/
│   ├── unit/
│   │   ├── identity/
│   │   └── tasks/
│   ├── integration/
│   │   ├── identity/
│   │   └── tasks/
│   ├── api/
│   │   └── v1/
│   └── conftest.py
├── observability/
│   ├── otel-collector-config.yaml
│   ├── prometheus.yml
│   ├── tempo.yaml
│   └── loki-config.yaml
├── scripts/
├── docker-compose.yml
├── pyproject.toml
├── uv.lock
├── alembic.ini
├── .env.example
├── .gitignore
└── README.md
```

## Structure notes

- `main.py` is the application composition root: create the FastAPI app, register lifespan, middleware, exception handlers, and the root API router. Keep business logic out of it.
- `api/v1/router.py` composes module routers under `/api/v1`. It should not contain business logic.
- Each business module owns its own routes and business components. Add files gradually; a small module may not need every file.
- `models.py` contains SQLAlchemy persistence models. `schemas.py` contains Pydantic API contracts. Do not use one as a substitute for the other.
- `repository.py` contains persistence operations or their concrete adapter. Add a separate interface/protocol only if it materially improves separation or testing.
- `service.py` coordinates a business use case and its transaction boundary.
- `db/base.py` defines shared SQLAlchemy metadata. Ensure Alembic imports the module model metadata so autogeneration sees all tables.
- `infrastructure/` contains technical integrations such as Redis and telemetry, not business rules.
- `migrations/` is the Alembic migration directory at the repository root in this proposed layout. Keep `alembic.ini` aligned with it.
- `tests/` mirrors the behavior being tested, not necessarily every production folder.
- API v2 should be introduced only when needed. Keep version-specific HTTP contracts separate while reusing application use cases when behavior is unchanged.

## Docker Compose / Dev Container plan

Use Docker Compose to run a development service plus infrastructure dependencies:

| Compose service | Purpose | Internal hostname/port |
|---|---|---|
| `dev` | Python toolchain and FastAPI process; VS Code attaches here | `dev` |
| `postgres` | PostgreSQL database | `postgres:5432` |
| `redis` | Cache and optional rate-limit storage | `redis:6379` |
| `otel-collector` | OTLP receiver and telemetry pipeline | `otel-collector:4317` / `4318` |
| `prometheus` | Scrape/store development metrics | `prometheus:9090` |
| `tempo` | Trace backend | `tempo:3200` (query/API; OTLP receiver depends on config) |
| `loki` | Log backend | `loki:3100` |
| `grafana` | Explore dashboards and telemetry | `grafana:3000` |

Inside a Compose network, containers use service DNS names (for example `postgres:5432`), not `localhost`. `localhost` inside a container refers to that same container. Publish only the host ports needed for local development. Use named volumes for persistent database and telemetry data, health checks for dependencies, and `.env`/secret handling that never commits real credentials.

The initial development container can run the FastAPI server with reload. A separate production application image and production-oriented Compose/deployment configuration are addressed in Phase 9.
