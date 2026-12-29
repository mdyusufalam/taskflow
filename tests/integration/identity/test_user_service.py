import pytest
import pytest_asyncio
from sqlalchemy.ext.asyncio import AsyncSession

from taskflow.modules.identity.exceptions import InvalidCredentialsError
from taskflow.modules.identity.models import User
from taskflow.modules.identity.repository import UserRepository
from taskflow.modules.identity.security import hash_password
from taskflow.modules.identity.service import UserService


@pytest_asyncio.fixture
async def persisted_active_user(
    db_session: AsyncSession,
) -> tuple[User, str]:
    repository = UserRepository(db_session)
    password = "CorrectPassword123!"
    user = await repository.create(
        email="credential-user@example.com",
        password_hash=hash_password(password),
        display_name="Credential User",
    )
    return user, password


@pytest.mark.asyncio
async def test_verify_credentials_returns_persisted_active_user(
    db_session: AsyncSession,
    persisted_active_user: tuple[User, str],
) -> None:
    expected_user, password = persisted_active_user
    service = UserService(db_session)

    user = await service.verify_credentials(
        email="credential-user@example.com",
        password=password,
    )

    assert user.id == expected_user.id
    assert user.is_active is True


@pytest.mark.asyncio
async def test_verify_credentials_rejects_incorrect_password(
    db_session: AsyncSession,
    persisted_active_user: tuple[User, str],
) -> None:
    user, _ = persisted_active_user
    service = UserService(db_session)

    with pytest.raises(InvalidCredentialsError):
        await service.verify_credentials(
            email=user.email,
            password="WrongPassword123!",
        )


@pytest.mark.asyncio
async def test_verify_credentials_rejects_unknown_email(
    db_session: AsyncSession,
) -> None:
    service = UserService(db_session)

    with pytest.raises(InvalidCredentialsError):
        await service.verify_credentials(
            email="unknown@example.com",
            password="AnyPassword123!",
        )


@pytest.mark.asyncio
async def test_verify_credentials_rejects_inactive_user(
    db_session: AsyncSession,
    persisted_active_user: tuple[User, str],
) -> None:
    user, password = persisted_active_user
    user.is_active = False
    await db_session.flush()
    service = UserService(db_session)

    with pytest.raises(InvalidCredentialsError):
        await service.verify_credentials(
            email=user.email,
            password=password,
        )


@pytest.mark.asyncio
async def test_verify_credentials_normalizes_email_for_persisted_user(
    db_session: AsyncSession,
    persisted_active_user: tuple[User, str],
) -> None:
    expected_user, password = persisted_active_user
    service = UserService(db_session)

    user = await service.verify_credentials(
        email="  CREDENTIAL-USER@EXAMPLE.COM  ",
        password=password,
    )

    assert user.id == expected_user.id
