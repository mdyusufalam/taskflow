
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from sqlalchemy.exc import IntegrityError

from taskflow.modules.identity.service import EmailAlreadyRegisteredError, UserService


@pytest.fixture
def session():
    mock_session = MagicMock()
    mock_session.commit = AsyncMock()
    mock_session.rollback = AsyncMock()
    return mock_session


@pytest.fixture
def user_service(session):
    return UserService(session)


@pytest.mark.asyncio
async def test_register_user_success(user_service, session):
    expected_user = SimpleNamespace(
        email="user@example.com",
        display_name="Test User",
        password_hash="hashed-password",
    )

    user_service.repository.get_by_email = AsyncMock(
        return_value=None
    )
    user_service.repository.create = AsyncMock(
        return_value=expected_user
    )

    with patch(
        "taskflow.modules.identity.service.hash_password",
        return_value="hashed-password",
    ) as mock_hash:
        result = await user_service.register_user(
            email="user@example.com",
            password="StrongPassword123!",
            display_name="Test User",
        )

    assert result is expected_user

    mock_hash.assert_called_once_with("StrongPassword123!")

    user_service.repository.get_by_email.assert_awaited_once_with(
        "user@example.com"
    )

    user_service.repository.create.assert_awaited_once_with(
        email="user@example.com",
        password_hash="hashed-password",
        display_name="Test User",
    )

    session.commit.assert_awaited_once()
    session.rollback.assert_not_awaited()


@pytest.mark.asyncio
async def test_register_user_normalizes_email_and_display_name(
    user_service,
):
    expected_user = SimpleNamespace(
        email="user@example.com"
    )

    user_service.repository.get_by_email = AsyncMock(
        return_value=None
    )
    user_service.repository.create = AsyncMock(
        return_value=expected_user
    )

    with patch(
        "taskflow.modules.identity.service.hash_password",
        return_value="hashed-password",
    ):
        await user_service.register_user(
            email="  USER@EXAMPLE.COM  ",
            password="StrongPassword123!",
            display_name="  Test User  ",
        )

    user_service.repository.get_by_email.assert_awaited_once_with(
        "user@example.com"
    )

    user_service.repository.create.assert_awaited_once_with(
        email="user@example.com",
        password_hash="hashed-password",
        display_name="Test User",
    )


@pytest.mark.asyncio
async def test_register_user_rejects_duplicate_email(
    user_service,
    session,
):
    existing_user = SimpleNamespace(
        email="user@example.com"
    )

    user_service.repository.get_by_email = AsyncMock(
        return_value=existing_user
    )
    user_service.repository.create = AsyncMock()

    with pytest.raises(EmailAlreadyRegisteredError):
        await user_service.register_user(
            email="user@example.com",
            password="StrongPassword123!",
            display_name="Test User",
        )

    user_service.repository.create.assert_not_awaited()
    session.commit.assert_not_awaited()
    session.rollback.assert_not_awaited()


@pytest.mark.asyncio
async def test_register_user_rolls_back_on_integrity_error(
    user_service,
    session,
):
    user_service.repository.get_by_email = AsyncMock(
        return_value=None
    )

    user_service.repository.create = AsyncMock(
        side_effect=IntegrityError(
            "INSERT",
            {},
            Exception("Unique constraint violation"),
        )
    )

    with patch(
        "taskflow.modules.identity.service.hash_password",
        return_value="hashed-password",
    ), pytest.raises(EmailAlreadyRegisteredError):
        await user_service.register_user(
            email="user@example.com",
            password="StrongPassword123!",
            display_name="Test User",
        )

    session.rollback.assert_awaited_once()
    session.commit.assert_not_awaited()


@pytest.mark.asyncio
async def test_register_user_rolls_back_on_unexpected_error(
    user_service,
    session,
):
    user_service.repository.get_by_email = AsyncMock(
        return_value=None
    )

    user_service.repository.create = AsyncMock(
        side_effect=RuntimeError(
            "Unexpected database failure"
        )
    )

    with patch(
        "taskflow.modules.identity.service.hash_password",
        return_value="hashed-password",
    ), pytest.raises(RuntimeError):
        await user_service.register_user(
            email="user@example.com",
            password="StrongPassword123!",
            display_name="Test User",
        )

    session.rollback.assert_awaited_once()
    session.commit.assert_not_awaited()
