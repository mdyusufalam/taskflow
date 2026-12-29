
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from taskflow.modules.identity.models import User
from taskflow.modules.identity.repository import UserRepository
from taskflow.modules.identity.security import hash_password


class EmailAlreadyRegisteredError(Exception):
    """Raised when an email address is already registered."""


class UserService:
    """Application services for Identity user operations."""

    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.repository = UserRepository(session)

    async def register_user(
        self,
        *,
        email: str,
        password: str,
        display_name: str,
    ) -> User:
        """
        Register a new user.

        Checks for duplicate email addresses, hashes the password,
        persists the user, and commits the transaction.
        """
        normalized_email = email.strip().lower()

        existing_user = await self.repository.get_by_email(
            normalized_email
        )

        if existing_user is not None:
            raise EmailAlreadyRegisteredError(
                "An account with this email address already exists."
            )

        hashed_password = hash_password(password)

        try:
            user = await self.repository.create(
                email=normalized_email,
                password_hash=hashed_password,
                display_name=display_name.strip(),
            )

            await self.session.commit()

            return user

        except IntegrityError as exc:
            await self.session.rollback()

            # The users table currently has a unique email constraint.
            # This also protects against concurrent registration requests.
            raise EmailAlreadyRegisteredError(
                "An account with this email address already exists."
            ) from exc

        except Exception:
            await self.session.rollback()
            raise
