import uuid
from typing import Annotated

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.ext.asyncio import AsyncSession

from taskflow.db.session import get_db_session
from taskflow.modules.identity.exceptions import InvalidAccessTokenError
from taskflow.modules.identity.models import User
from taskflow.modules.identity.security import decode_access_token
from taskflow.modules.identity.service import UserService

_bearer_scheme = HTTPBearer(auto_error=False)


def get_user_service(
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> UserService:
    """Provide the Identity module's user service."""
    return UserService(session)


UserServiceDependency = Annotated[
    UserService,
    Depends(get_user_service),
]


def _authentication_error() -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials.",
        headers={"WWW-Authenticate": "Bearer"},
    )


async def get_current_user(
    credentials: Annotated[
        HTTPAuthorizationCredentials | None,
        Depends(_bearer_scheme),
    ],
    user_service: UserServiceDependency,
) -> User:
    """Validate the bearer token and resolve its active user."""
    if credentials is None:
        raise _authentication_error()

    try:
        claims = decode_access_token(credentials.credentials, user_service.settings)
    except InvalidAccessTokenError as exc:
        raise _authentication_error() from exc

    try:
        user_id = uuid.UUID(claims["sub"])
    except (KeyError, TypeError, ValueError) as exc:
        raise _authentication_error() from exc

    user = await user_service.get_active_user_by_id(user_id)
    if user is None:
        raise _authentication_error()

    return user


CurrentUser = Annotated[User, Depends(get_current_user)]
