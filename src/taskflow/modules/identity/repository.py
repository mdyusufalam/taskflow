import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from taskflow.modules.identity.models import User


class UserRepository:
    """Database operations for Identity users."""

    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def get_by_email(self, email: str) -> User | None:
        """
        Retrieve a user by email.

        Returns None when no matching user exists.
        """
        statement = select(User).where(User.email == email)

        result = await self.session.execute(statement)

        return result.scalar_one_or_none()

    async def get_by_id(self, user_id: uuid.UUID) -> User | None:
        """Retrieve a user by UUID."""
        statement = select(User).where(User.id == user_id)
        result = await self.session.execute(statement)
        return result.scalar_one_or_none()

    async def create(
        self,
        *,
        email: str,
        password_hash: str,
        display_name: str,
    ) -> User:
        """
        Create and persist a new user.

        Flushes changes to the database without committing
        the transaction.
        """
        user = User(
            email=email,
            password_hash=password_hash,
            display_name=display_name,
        )

        self.session.add(user)

        await self.session.flush()
        await self.session.refresh(user)

        return user
