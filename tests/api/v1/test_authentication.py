import uuid
from datetime import UTC, datetime, timedelta
from types import SimpleNamespace
from unittest.mock import AsyncMock

import jwt
import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from taskflow.core.config import Settings
from taskflow.modules.identity.dependencies import CurrentUser, get_user_service
from taskflow.modules.identity.security import create_access_token


@pytest.fixture
def current_user_context():
    settings = Settings()
    user = SimpleNamespace(
        id=uuid.uuid4(),
        email="current@example.com",
        is_active=True,
    )
    user_service = SimpleNamespace(
        settings=settings,
        get_active_user_by_id=AsyncMock(return_value=user),
    )
    test_app = FastAPI()

    @test_app.get("/protected")
    async def protected_endpoint(current_user: CurrentUser):
        return {"user_id": str(current_user.id)}

    test_app.dependency_overrides[get_user_service] = lambda: user_service
    return test_app, user_service, settings, user


@pytest.fixture
def current_user_client(current_user_context):
    test_app, user_service, settings, user = current_user_context
    with TestClient(test_app) as client:
        yield client, user_service, settings, user


def _expired_token(settings: Settings) -> str:
    now = datetime.now(UTC)
    claims = {
        "sub": str(uuid.uuid4()),
        "iss": settings.jwt_issuer,
        "aud": settings.jwt_audience,
        "exp": int((now - timedelta(minutes=1)).timestamp()),
        "iat": int((now - timedelta(minutes=2)).timestamp()),
        "jti": str(uuid.uuid4()),
    }
    return jwt.encode(
        claims,
        settings.jwt_secret_key.get_secret_value(),
        algorithm="HS256",
    )


def _malformed_subject_token(settings: Settings) -> str:
    now = datetime.now(UTC)
    claims = {
        "sub": "not-a-uuid",
        "iss": settings.jwt_issuer,
        "aud": settings.jwt_audience,
        "exp": int((now + timedelta(minutes=5)).timestamp()),
        "iat": int(now.timestamp()),
        "jti": str(uuid.uuid4()),
    }
    return jwt.encode(
        claims,
        settings.jwt_secret_key.get_secret_value(),
        algorithm="HS256",
    )


def test_current_user_missing_authorization_returns_401(current_user_client):
    client, user_service, _, _ = current_user_client

    response = client.get("/protected")

    assert response.status_code == 401
    assert response.headers["www-authenticate"] == "Bearer"
    user_service.get_active_user_by_id.assert_not_awaited()


def test_current_user_unsupported_scheme_returns_401(current_user_client):
    client, user_service, _, _ = current_user_client

    response = client.get(
        "/protected",
        headers={"Authorization": "Basic dXNlcjpwYXNz"},
    )

    assert response.status_code == 401
    assert response.headers["www-authenticate"] == "Bearer"
    user_service.get_active_user_by_id.assert_not_awaited()


@pytest.mark.parametrize(
    "token_factory",
    [
        lambda settings: "not-a-jwt",
        _expired_token,
        _malformed_subject_token,
    ],
    ids=["invalid-jwt", "expired-jwt", "malformed-subject"],
)
def test_current_user_invalid_token_cases_return_401(
    current_user_client,
    token_factory,
):
    client, user_service, settings, _ = current_user_client

    response = client.get(
        "/protected",
        headers={"Authorization": f"Bearer {token_factory(settings)}"},
    )

    assert response.status_code == 401
    assert response.headers["www-authenticate"] == "Bearer"
    user_service.get_active_user_by_id.assert_not_awaited()


def test_current_user_valid_token_returns_expected_user(current_user_client):
    client, user_service, settings, user = current_user_client
    token = create_access_token(user.id, settings)

    response = client.get(
        "/protected",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 200
    assert response.json() == {"user_id": str(user.id)}
    user_service.get_active_user_by_id.assert_awaited_once_with(user.id)


def test_current_user_does_not_convert_database_errors_to_401(
    current_user_client,
):
    client, user_service, settings, user = current_user_client
    user_service.get_active_user_by_id.side_effect = RuntimeError(
        "database unavailable"
    )
    token = create_access_token(user.id, settings)

    with pytest.raises(RuntimeError, match="database unavailable"):
        client.get(
            "/protected",
            headers={"Authorization": f"Bearer {token}"},
        )
