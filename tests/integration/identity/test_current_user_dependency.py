import uuid
from collections.abc import AsyncGenerator

import pytest
import pytest_asyncio
from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from taskflow.modules.identity.dependencies import CurrentUser, get_user_service
from taskflow.modules.identity.repository import UserRepository
from taskflow.modules.identity.router import router as identity_router
from taskflow.modules.identity.security import create_access_token
from taskflow.modules.identity.service import UserService


@pytest.fixture
def protected_app(db_session: AsyncSession) -> tuple[FastAPI, UserService]:
    app = FastAPI()
    user_service = UserService(db_session)
    app.dependency_overrides[get_user_service] = lambda: user_service
    app.include_router(identity_router, prefix="/api/v1")

    @app.get("/protected")
    async def protected_endpoint(current_user: CurrentUser) -> dict[str, str]:
        return {
            "user_id": str(current_user.id),
            "email": current_user.email,
        }

    return app, user_service


@pytest_asyncio.fixture
async def protected_client(
    protected_app: tuple[FastAPI, UserService],
) -> AsyncGenerator[AsyncClient, None]:
    app, _ = protected_app
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        yield client


@pytest.mark.asyncio
async def test_current_user_rejects_token_for_nonexistent_user(
    protected_app: tuple[FastAPI, UserService],
    protected_client: AsyncClient,
) -> None:
    _, user_service = protected_app
    token = create_access_token(uuid.uuid4(), user_service.settings)

    response = await protected_client.get(
        "/protected",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 401
    assert response.headers["www-authenticate"] == "Bearer"


@pytest.mark.asyncio
async def test_current_user_rejects_inactive_persisted_user(
    db_session: AsyncSession,
    protected_app: tuple[FastAPI, UserService],
    protected_client: AsyncClient,
) -> None:
    _, user_service = protected_app
    user = await UserRepository(db_session).create(
        email="inactive-auth@example.com",
        password_hash="unused-for-authentication",
        display_name="Inactive Auth User",
    )
    user.is_active = False
    await db_session.flush()
    token = create_access_token(user.id, user_service.settings)

    response = await protected_client.get(
        "/protected",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 401
    assert response.headers["www-authenticate"] == "Bearer"


@pytest.mark.asyncio
async def test_current_user_returns_active_persisted_user(
    db_session: AsyncSession,
    protected_app: tuple[FastAPI, UserService],
    protected_client: AsyncClient,
) -> None:
    _, user_service = protected_app
    user = await UserRepository(db_session).create(
        email="active-auth@example.com",
        password_hash="unused-for-authentication",
        display_name="Active Auth User",
    )
    token = create_access_token(user.id, user_service.settings)

    response = await protected_client.get(
        "/protected",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 200
    assert response.json() == {
        "user_id": str(user.id),
        "email": user.email,
    }


@pytest.mark.asyncio
async def test_registration_login_token_authenticates_against_protected_endpoint(
    protected_client: AsyncClient,
) -> None:
    email = "registration-login-flow@example.com"
    password = "CorrectPassword123!"

    registration_response = await protected_client.post(
        "/api/v1/identity/register",
        json={
            "email": email,
            "password": password,
            "display_name": "Registration Login Flow",
        },
    )

    assert registration_response.status_code == 201
    registered_user = registration_response.json()
    assert "password" not in registered_user
    assert "password_hash" not in registered_user

    invalid_login_response = await protected_client.post(
        "/api/v1/identity/login",
        json={"email": email, "password": "WrongPassword123!"},
    )
    assert invalid_login_response.status_code == 401
    assert invalid_login_response.headers["www-authenticate"] == "Bearer"

    login_response = await protected_client.post(
        "/api/v1/identity/login",
        json={"email": email, "password": password},
    )

    assert login_response.status_code == 200
    login_result = login_response.json()
    assert login_result["token_type"] == "bearer"
    assert login_result["expires_in"] > 0
    assert login_result["user"]["id"] == registered_user["id"]
    assert "password" not in login_result
    assert "password_hash" not in login_result
    assert "password_hash" not in login_result["user"]

    protected_response = await protected_client.get(
        "/protected",
        headers={"Authorization": f"Bearer {login_result['access_token']}"},
    )

    assert protected_response.status_code == 200
    assert protected_response.json() == {
        "user_id": registered_user["id"],
        "email": email,
    }
