
import uuid

import pytest
import pytest_asyncio
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from taskflow.db.session import engine
from taskflow.modules.identity.models import User
from taskflow.modules.identity.repository import UserRepository


@pytest_asyncio.fixture(
    scope="function",
    loop_scope="function",
)
async def db_session():
    """Provide an isolated database session for each test."""

    async with engine.connect() as connection:
        transaction = await connection.begin()

        session = AsyncSession(
            bind=connection,
            expire_on_commit=False,
            join_transaction_mode="create_savepoint",
        )

        try:
            yield session
        finally:
            await session.close()
            await transaction.rollback()


@pytest.fixture
def repository(db_session: AsyncSession) -> UserRepository:
    return UserRepository(db_session)


@pytest.mark.asyncio
async def test_create_user_success(
    db_session: AsyncSession,
    repository: UserRepository,
) -> None:
    user = await repository.create(
        email="repository@example.com",
        password_hash="test_argon2_hash",
        display_name="Repository Test",
    )

    assert user.id is not None
    assert isinstance(user.id, uuid.UUID)
    assert user.email == "repository@example.com"
    assert user.password_hash == "test_argon2_hash"
    assert user.display_name == "Repository Test"

    result = await db_session.execute(
        select(User).where(User.id == user.id)
    )

    persisted_user = result.scalar_one_or_none()

    assert persisted_user is not None
    assert persisted_user.email == "repository@example.com"


@pytest.mark.asyncio
async def test_get_user_by_email(
    repository: UserRepository,
) -> None:
    await repository.create(
        email="lookup@example.com",
        password_hash="test_hash",
        display_name="Lookup User",
    )

    user = await repository.get_by_email("lookup@example.com")

    assert user is not None
    assert user.email == "lookup@example.com"
    assert user.display_name == "Lookup User"


@pytest.mark.asyncio
async def test_get_user_by_nonexistent_email(
    repository: UserRepository,
) -> None:
    user = await repository.get_by_email(
        "nonexistent@example.com"
    )

    assert user is None


@pytest.mark.asyncio
async def test_user_id_is_uuid(
    repository: UserRepository,
) -> None:
    user = await repository.create(
        email="uuid@example.com",
        password_hash="test_hash",
        display_name="UUID User",
    )

    assert isinstance(user.id, uuid.UUID)


@pytest.mark.asyncio
async def test_user_is_active_by_default(
    repository: UserRepository,
) -> None:
    user = await repository.create(
        email="active@example.com",
        password_hash="test_hash",
        display_name="Active User",
    )

    assert user.is_active is True


@pytest.mark.asyncio
async def test_email_verification_is_empty_by_default(
    repository: UserRepository,
) -> None:
    user = await repository.create(
        email="unverified@example.com",
        password_hash="test_hash",
        display_name="Unverified User",
    )

    assert user.email_verified_at is None


@pytest.mark.asyncio
async def test_user_timestamps_are_populated(
    repository: UserRepository,
) -> None:
    user = await repository.create(
        email="timestamp@example.com",
        password_hash="test_hash",
        display_name="Timestamp User",
    )

    assert user.created_at is not None
    assert user.updated_at is not None


@pytest.mark.asyncio
async def test_password_hash_is_stored_not_plaintext(
    db_session: AsyncSession,
    repository: UserRepository,
) -> None:
    plaintext_password = "DisposableTestPassword123!"
    password_hash = "test_argon2_hash"

    user = await repository.create(
        email="password@example.com",
        password_hash=password_hash,
        display_name="Password User",
    )

    result = await db_session.execute(
        select(User).where(User.id == user.id)
    )

    persisted_user = result.scalar_one()

    assert persisted_user.password_hash == password_hash
    assert persisted_user.password_hash != plaintext_password


@pytest.mark.asyncio
async def test_duplicate_email_is_rejected(
    db_session: AsyncSession,
    repository: UserRepository,
) -> None:
    await repository.create(
        email="duplicate@example.com",
        password_hash="first_hash",
        display_name="First User",
    )

    duplicate_user = User(
        email="duplicate@example.com",
        password_hash="second_hash",
        display_name="Second User",
    )

    db_session.add(duplicate_user)

    with pytest.raises(IntegrityError):
        await db_session.flush()

    await db_session.rollback()


@pytest.mark.asyncio
async def test_email_not_null_constraint(
    db_session: AsyncSession,
) -> None:
    user = User(
        email=None,
        password_hash="test_hash",
        display_name="Invalid User",
    )

    db_session.add(user)

    with pytest.raises(IntegrityError):
        await db_session.flush()

    await db_session.rollback()


@pytest.mark.asyncio
async def test_repository_does_not_commit_transaction(
    db_session: AsyncSession,
    repository: UserRepository,
) -> None:
    user = await repository.create(
        email="transaction@example.com",
        password_hash="test_hash",
        display_name="Transaction User",
    )

    assert user.id is not None

    assert db_session.in_transaction()


@pytest_asyncio.fixture(
    scope="function",
    loop_scope="function",
    autouse=True,
)
async def dispose_engine_after_test():
    yield
    await engine.dispose()