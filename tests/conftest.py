import os
from collections.abc import AsyncGenerator

# Keep application imports in tests independent of a developer or production
# signing key. Individual JWT tests also construct Settings with test values.
os.environ["JWT_SECRET_KEY"] = "taskflow-test-only-jwt-key-not-for-runtime-2026"

import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from taskflow.db.session import engine, get_db_session
from taskflow.main import app


@pytest_asyncio.fixture(
    scope="function",
    loop_scope="function",
)
async def db_session() -> AsyncGenerator[AsyncSession, None]:
    """Provide a database session isolated by an outer transaction."""

    # Prevent pooled asyncpg connections from being reused across
    # different asyncio event loops.
    await engine.dispose()

    async with engine.connect() as connection:
        outer_transaction = await connection.begin()

        session = AsyncSession(
            bind=connection,
            expire_on_commit=False,
            join_transaction_mode="create_savepoint",
        )

        try:
            yield session
        finally:
            await session.close()

            if outer_transaction.is_active:
                await outer_transaction.rollback()

    await engine.dispose()


@pytest_asyncio.fixture(
    scope="function",
    loop_scope="function",
)
async def async_client(
    db_session: AsyncSession,
) -> AsyncGenerator[AsyncClient, None]:
    """Provide an HTTP client using the test-controlled database session."""

    async def override_get_db_session() -> AsyncGenerator[AsyncSession, None]:
        yield db_session

    original_overrides = app.dependency_overrides.copy()

    app.dependency_overrides[get_db_session] = override_get_db_session

    try:
        transport = ASGITransport(app=app)

        async with AsyncClient(
            transport=transport,
            base_url="http://test",
        ) as client:
            yield client
    finally:
        app.dependency_overrides = original_overrides
