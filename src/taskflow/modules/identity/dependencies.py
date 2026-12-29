
from typing import Annotated

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from taskflow.db.session import get_db_session
from taskflow.modules.identity.service import UserService


def get_user_service(
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> UserService:
    """Provide the Identity module's user service."""
    return UserService(session)


UserServiceDependency = Annotated[
    UserService,
    Depends(get_user_service),
]
