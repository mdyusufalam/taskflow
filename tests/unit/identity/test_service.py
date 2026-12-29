import uuid
from datetime import UTC, datetime
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from pwdlib.exceptions import UnknownHashError
from pydantic import SecretStr
from sqlalchemy.exc import IntegrityError

from taskflow.core.config import Settings
from taskflow.modules.identity.exceptions import (
    InvalidCredentialsError,
    InvalidStoredPasswordHashError,
)
from taskflow.modules.identity.service import (
    EmailAlreadyRegisteredError,
    UserService,
)

TEST_JWT_SECRET = "taskflow-service-test-only-signing-key-material-32-bytes"


@pytest.fixture
def session():
    mock_session = MagicMock()
    mock_session.commit = AsyncMock()
    mock_session.rollback = AsyncMock()
    return mock_session


@pytest.fixture
def user_service(session):
    return UserService(session)


def make_test_settings() -> Settings:
    return Settings(
        _env_file=None,
        jwt_secret_key=SecretStr(TEST_JWT_SECRET),
    )


@pytest.mark.asyncio
async def test_login_user_returns_token_and_safe_user_information(session):
    settings = make_test_settings()
    service = UserService(session, settings)
    user = SimpleNamespace(
        id=uuid.uuid4(),
        email="login@example.com",
        display_name="Login User",
        is_active=True,
        email_verified_at=None,
        created_at=datetime.now(UTC),
        password_hash="must-not-be-returned",
    )
    service.verify_credentials = AsyncMock(return_value=user)

    with patch(
        "taskflow.modules.identity.service.create_access_token",
        return_value="signed-test-token",
    ) as token_factory:
        result = await service.login_user(
            email="login@example.com",
            password="CorrectPassword123!",
        )

    token_factory.assert_called_once_with(user.id, settings)
    service.verify_credentials.assert_awaited_once_with(
        email="login@example.com",
        password="CorrectPassword123!",
    )
    assert result.access_token == "signed-test-token"
    assert result.token_type == "bearer"
    assert result.expires_in == settings.access_token_lifetime_seconds
    assert result.user.id == user.id
    assert result.user.email == user.email
    assert result.user.display_name == user.display_name
    assert not hasattr(result.user, "password_hash")
    session.commit.assert_not_awaited()
    session.rollback.assert_not_awaited()


@pytest.mark.asyncio
async def test_login_user_propagates_invalid_credentials(session):
    service = UserService(session, make_test_settings())
    service.verify_credentials = AsyncMock(
        side_effect=InvalidCredentialsError("Invalid email or password.")
    )

    with (
        patch("taskflow.modules.identity.service.create_access_token") as token_factory,
        pytest.raises(InvalidCredentialsError, match="Invalid email or password"),
    ):
        await service.login_user(
            email="unknown@example.com",
            password="IncorrectPassword123!",
        )

    token_factory.assert_not_called()


@pytest.mark.asyncio
async def test_login_user_propagates_token_generation_errors(session):
    service = UserService(session, make_test_settings())
    user = SimpleNamespace(
        id=uuid.uuid4(),
        email="login@example.com",
        display_name="Login User",
        is_active=True,
        email_verified_at=None,
        created_at=datetime.now(UTC),
    )
    service.verify_credentials = AsyncMock(return_value=user)

    with (
        patch(
            "taskflow.modules.identity.service.create_access_token",
            side_effect=RuntimeError("signer failed"),
        ),
        pytest.raises(RuntimeError, match="signer failed"),
    ):
        await service.login_user(
            email="login@example.com",
            password="CorrectPassword123!",
        )


@pytest.mark.asyncio
async def test_verify_credentials_returns_active_user(
    user_service,
    session,
):
    expected_user = SimpleNamespace(
        email="user@example.com",
        password_hash="stored-hash",
        is_active=True,
    )
    user_service.repository.get_by_email = AsyncMock(return_value=expected_user)

    with patch(
        "taskflow.modules.identity.service.asyncio.to_thread",
        new=AsyncMock(return_value=True),
    ) as verify_in_thread:
        result = await user_service.verify_credentials(
            email="user@example.com",
            password="CorrectPassword123!",
        )

    assert result is expected_user
    user_service.repository.get_by_email.assert_awaited_once_with("user@example.com")
    verify_in_thread.assert_awaited_once()
    assert verify_in_thread.await_args.args[0].__name__ == "verify_password"
    assert verify_in_thread.await_args.args[1:] == (
        "CorrectPassword123!",
        "stored-hash",
    )
    session.commit.assert_not_awaited()
    session.rollback.assert_not_awaited()


@pytest.mark.asyncio
async def test_verify_credentials_normalizes_email(user_service):
    expected_user = SimpleNamespace(
        password_hash="stored-hash",
        is_active=True,
    )
    user_service.repository.get_by_email = AsyncMock(return_value=expected_user)

    with patch(
        "taskflow.modules.identity.service.asyncio.to_thread",
        new=AsyncMock(return_value=True),
    ):
        await user_service.verify_credentials(
            email="  USER@EXAMPLE.COM  ",
            password="CorrectPassword123!",
        )

    user_service.repository.get_by_email.assert_awaited_once_with("user@example.com")


@pytest.mark.asyncio
async def test_verify_credentials_rejects_incorrect_password(user_service):
    user = SimpleNamespace(password_hash="stored-hash", is_active=True)
    user_service.repository.get_by_email = AsyncMock(return_value=user)

    with (
        patch(
            "taskflow.modules.identity.service.asyncio.to_thread",
            new=AsyncMock(return_value=False),
        ),
        pytest.raises(InvalidCredentialsError),
    ):
        await user_service.verify_credentials(
            email="user@example.com",
            password="WrongPassword123!",
        )


@pytest.mark.asyncio
async def test_verify_credentials_uses_dummy_hash_for_missing_user(
    user_service,
):
    user_service.repository.get_by_email = AsyncMock(return_value=None)

    with (
        patch(
            "taskflow.modules.identity.service.asyncio.to_thread",
            new=AsyncMock(return_value=False),
        ) as verify_in_thread,
        pytest.raises(InvalidCredentialsError),
    ):
        await user_service.verify_credentials(
            email="missing@example.com",
            password="AnyPassword123!",
        )

    user_service.repository.get_by_email.assert_awaited_once_with("missing@example.com")
    verify_in_thread.assert_awaited_once()
    assert verify_in_thread.await_args.args[0].__name__ == "verify_password"
    assert verify_in_thread.await_args.args[1] == "AnyPassword123!"
    dummy_hash = verify_in_thread.await_args.args[2]
    assert dummy_hash.startswith("$argon2id$")


@pytest.mark.asyncio
async def test_verify_credentials_rejects_inactive_user(user_service):
    user = SimpleNamespace(password_hash="stored-hash", is_active=False)
    user_service.repository.get_by_email = AsyncMock(return_value=user)

    with (
        patch(
            "taskflow.modules.identity.service.asyncio.to_thread",
            new=AsyncMock(return_value=True),
        ),
        pytest.raises(InvalidCredentialsError),
    ):
        await user_service.verify_credentials(
            email="user@example.com",
            password="CorrectPassword123!",
        )


@pytest.mark.asyncio
async def test_verify_credentials_surfaces_invalid_stored_hash(user_service):
    user = SimpleNamespace(password_hash="malformed-hash", is_active=True)
    user_service.repository.get_by_email = AsyncMock(return_value=user)

    with (
        patch(
            "taskflow.modules.identity.service.asyncio.to_thread",
            new=AsyncMock(side_effect=UnknownHashError("unknown hash")),
        ),
        pytest.raises(InvalidStoredPasswordHashError),
    ):
        await user_service.verify_credentials(
            email="user@example.com",
            password="CorrectPassword123!",
        )


@pytest.mark.asyncio
async def test_register_user_success(user_service, session):
    expected_user = SimpleNamespace(
        email="user@example.com",
        display_name="Test User",
        password_hash="hashed-password",
    )

    user_service.repository.get_by_email = AsyncMock(return_value=None)
    user_service.repository.create = AsyncMock(return_value=expected_user)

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

    user_service.repository.get_by_email.assert_awaited_once_with("user@example.com")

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
    expected_user = SimpleNamespace(email="user@example.com")

    user_service.repository.get_by_email = AsyncMock(return_value=None)
    user_service.repository.create = AsyncMock(return_value=expected_user)

    with patch(
        "taskflow.modules.identity.service.hash_password",
        return_value="hashed-password",
    ):
        await user_service.register_user(
            email="  USER@EXAMPLE.COM  ",
            password="StrongPassword123!",
            display_name="  Test User  ",
        )

    user_service.repository.get_by_email.assert_awaited_once_with("user@example.com")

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
    existing_user = SimpleNamespace(email="user@example.com")

    user_service.repository.get_by_email = AsyncMock(return_value=existing_user)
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
    user_service.repository.get_by_email = AsyncMock(return_value=None)

    user_service.repository.create = AsyncMock(
        side_effect=IntegrityError(
            "INSERT",
            {},
            Exception("Unique constraint violation"),
        )
    )

    with (
        patch(
            "taskflow.modules.identity.service.hash_password",
            return_value="hashed-password",
        ),
        pytest.raises(EmailAlreadyRegisteredError),
    ):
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
    user_service.repository.get_by_email = AsyncMock(return_value=None)

    user_service.repository.create = AsyncMock(
        side_effect=RuntimeError("Unexpected database failure")
    )

    with (
        patch(
            "taskflow.modules.identity.service.hash_password",
            return_value="hashed-password",
        ),
        pytest.raises(RuntimeError),
    ):
        await user_service.register_user(
            email="user@example.com",
            password="StrongPassword123!",
            display_name="Test User",
        )

    session.rollback.assert_awaited_once()
    session.commit.assert_not_awaited()
