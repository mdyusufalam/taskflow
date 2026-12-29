 
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest
from fastapi.testclient import TestClient

from taskflow.main import app
from taskflow.modules.identity.dependencies import get_user_service
from taskflow.modules.identity.service import EmailAlreadyRegisteredError


@pytest.fixture
def mock_user_service():
    service = AsyncMock()

    service.register_user.return_value = SimpleNamespace(
        id="7b9f5e3a-2c41-4d8a-9f6b-1a2c3d4e5f60",
        email="test@example.com",
        display_name="Test User",
        is_active=True,
        email_verified_at=None,
        created_at="2026-01-01T10:00:00Z",
    )

    return service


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
