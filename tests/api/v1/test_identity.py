import uuid
from datetime import UTC, datetime
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest
from fastapi.testclient import TestClient

from taskflow.main import app
from taskflow.modules.identity.dependencies import get_user_service
from taskflow.modules.identity.exceptions import InvalidCredentialsError
from taskflow.modules.identity.service import (
    AuthenticatedUserInfo,
    EmailAlreadyRegisteredError,
    LoginResult,
)


@pytest.fixture
def mock_user_service():
    service = AsyncMock()
    service.login_user.return_value = LoginResult(
        access_token="test-access-token",
        token_type="bearer",
        expires_in=900,
        user=AuthenticatedUserInfo(
            id=uuid.UUID("7b9f5e3a-2c41-4d8a-9f6b-1a2c3d4e5f60"),
            email="test@example.com",
            display_name="Test User",
            is_active=True,
            email_verified_at=None,
            created_at=datetime(2026, 1, 1, 10, 0, tzinfo=UTC),
        ),
    )

    service.register_user.return_value = SimpleNamespace(
        id="7b9f5e3a-2c41-4d8a-9f6b-1a2c3d4e5f60",
        email="test@example.com",
        display_name="Test User",
        is_active=True,
        email_verified_at=None,
        created_at="2026-01-01T10:00:00Z",
    )

    return service


def test_login_user_success(client, mock_user_service):
    response = client.post(
        "/api/v1/identity/login",
        json={
            "email": "  TEST@EXAMPLE.COM  ",
            "password": "StrongPassword123!",
        },
    )

    assert response.status_code == 200
    response_data = response.json()
    assert response_data["access_token"] == "test-access-token"
    assert response_data["token_type"] == "bearer"
    assert response_data["expires_in"] == 900
    assert response_data["user"]["id"] == (
        "7b9f5e3a-2c41-4d8a-9f6b-1a2c3d4e5f60"
    )
    assert response_data["user"]["email"] == "test@example.com"
    assert response_data["user"]["display_name"] == "Test User"
    assert "password" not in response_data
    assert "password_hash" not in response_data
    assert "password_hash" not in response_data["user"]

    mock_user_service.login_user.assert_awaited_once_with(
        email="test@example.com",
        password="StrongPassword123!",
    )


def test_login_user_invalid_credentials_returns_generic_401(
    client,
    mock_user_service,
):
    mock_user_service.login_user.side_effect = InvalidCredentialsError(
        "Invalid email or password."
    )

    response = client.post(
        "/api/v1/identity/login",
        json={
            "email": "test@example.com",
            "password": "StrongPassword123!",
        },
    )

    assert response.status_code == 401
    assert response.json()["detail"] == "Invalid email or password."
    assert response.headers["www-authenticate"] == "Bearer"


@pytest.mark.parametrize(
    "payload",
    [
        {"email": "invalid-email", "password": "StrongPassword123!"},
        {"email": "test@example.com", "password": ""},
        {"email": "test@example.com", "password": "Short123!"},
        {"email": "test@example.com", "password": "A" * 129},
        {"email": "test@example.com"},
        {"password": "StrongPassword123!"},
    ],
)
def test_login_user_invalid_request_returns_422(
    client,
    mock_user_service,
    payload,
):
    response = client.post("/api/v1/identity/login", json=payload)

    assert response.status_code == 422
    mock_user_service.login_user.assert_not_awaited()


def test_login_user_does_not_convert_unexpected_errors_to_401(
    client,
    mock_user_service,
):
    mock_user_service.login_user.side_effect = RuntimeError("unexpected failure")

    with pytest.raises(RuntimeError, match="unexpected failure"):
        client.post(
            "/api/v1/identity/login",
            json={
                "email": "test@example.com",
                "password": "StrongPassword123!",
            },
        )


@pytest.fixture
def client(mock_user_service):
    original_overrides = app.dependency_overrides.copy()
    app.dependency_overrides[get_user_service] = (
        lambda: mock_user_service
    )

    try:
        with TestClient(app) as test_client:
            yield test_client
    finally:
        app.dependency_overrides = original_overrides


def test_register_user_success(client, mock_user_service):
    payload = {
        "email": "test@example.com",
        "password": "StrongPassword123!",
        "display_name": "Test User",
    }

    response = client.post(
        "/api/v1/identity/register",
        json=payload,
    )

    assert response.status_code == 201

    response_data = response.json()

    assert response_data["id"] == (
        "7b9f5e3a-2c41-4d8a-9f6b-1a2c3d4e5f60"
    )
    assert response_data["email"] == "test@example.com"
    assert response_data["display_name"] == "Test User"

    assert "password" not in response_data
    assert "password_hash" not in response_data

    mock_user_service.register_user.assert_awaited_once_with(
        email="test@example.com",
        password="StrongPassword123!",
        display_name="Test User",
    )


def test_register_user_duplicate_email(client, mock_user_service):
    mock_user_service.register_user.side_effect = (
        EmailAlreadyRegisteredError(
            "An account with this email address already exists."
        )
    )

    payload = {
        "email": "test@example.com",
        "password": "StrongPassword123!",
        "display_name": "Test User",
    }

    response = client.post(
        "/api/v1/identity/register",
        json=payload,
    )

    assert response.status_code == 409

    response_data = response.json()

    assert response_data["detail"] == (
        "An account with this email address already exists."
    )

    mock_user_service.register_user.assert_awaited_once()



def test_register_user_invalid_email(client, mock_user_service):
    payload = {
        "email": "invalid-email",
        "password": "StrongPassword123!",
        "display_name": "Test User",
    }

    response = client.post(
        "/api/v1/identity/register",
        json=payload,
    )

    assert response.status_code == 422

    mock_user_service.register_user.assert_not_awaited()


def test_register_user_missing_email(client, mock_user_service):
    payload = {
        "password": "StrongPassword123!",
        "display_name": "Test User",
    }

    response = client.post("/api/v1/identity/register", json=payload)

    assert response.status_code == 422
    mock_user_service.register_user.assert_not_awaited()


def test_register_user_missing_password(client, mock_user_service):
    payload = {
        "email": "test@example.com",
        "display_name": "Test User",
    }

    response = client.post("/api/v1/identity/register", json=payload)

    assert response.status_code == 422
    mock_user_service.register_user.assert_not_awaited()


def test_register_user_missing_display_name(client, mock_user_service):
    payload = {
        "email": "test@example.com",
        "password": "StrongPassword123!",
    }

    response = client.post("/api/v1/identity/register", json=payload)

    assert response.status_code == 422
    mock_user_service.register_user.assert_not_awaited()


def test_register_user_password_too_short(client, mock_user_service):
    payload = {
        "email": "test@example.com",
        "password": "Short123!",
        "display_name": "Test User",
    }

    response = client.post("/api/v1/identity/register", json=payload)

    assert response.status_code == 422
    mock_user_service.register_user.assert_not_awaited()


def test_register_user_password_too_long(client, mock_user_service):
    payload = {
        "email": "test@example.com",
        "password": "A" * 129,
        "display_name": "Test User",
    }

    response = client.post("/api/v1/identity/register", json=payload)

    assert response.status_code == 422
    mock_user_service.register_user.assert_not_awaited()


def test_register_user_display_name_too_long(client, mock_user_service):
    payload = {
        "email": "test@example.com",
        "password": "StrongPassword123!",
        "display_name": "A" * 101,
    }

    response = client.post("/api/v1/identity/register", json=payload)

    assert response.status_code == 422
    mock_user_service.register_user.assert_not_awaited()


def test_register_user_empty_display_name(client, mock_user_service):
    payload = {
        "email": "test@example.com",
        "password": "StrongPassword123!",
        "display_name": "   ",
    }

    response = client.post("/api/v1/identity/register", json=payload)

    assert response.status_code == 422
    mock_user_service.register_user.assert_not_awaited()
