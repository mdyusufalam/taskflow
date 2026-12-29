import asyncio

from pwdlib.exceptions import UnknownHashError
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from taskflow.modules.identity.exceptions import (
    InvalidCredentialsError,
    InvalidStoredPasswordHashError,
)
from taskflow.modules.identity.models import User
from taskflow.modules.identity.repository import UserRepository
from taskflow.modules.identity.security import hash_password, verify_password

# A valid Argon2id hash used to perform comparable password work for
# nonexistent users. The corresponding plaintext is not needed at runtime.
_DUMMY_PASSWORD_HASH = (
    "$argon2id$v=19$m=65536,t=3,p=4$P6hVVmmP+WKFs1QQvemJoA$"
    "Ix0tBwqo+QkarsZ2kSOnFLYeFOoRSsogIzFTgcy4P+M"
)


class EmailAlreadyRegisteredError(Exception):
    """Raised when an email address is already registered."""


class UserService:
    """Application services for Identity user operations."""

    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.repository = UserRepository(session)

    async def verify_credentials(self, *, email: str, password: str) -> User:
        """Verify credentials for an active user without changing the database."""
        normalized_email = email.strip().lower()
        user = await self.repository.get_by_email(normalized_email)

        password_hash = user.password_hash if user is not None else _DUMMY_PASSWORD_HASH

        try:
            password_matches = await asyncio.to_thread(
                verify_password,
                password,
                password_hash,
            )
        except UnknownHashError as exc:
            raise InvalidStoredPasswordHashError(
                "The stored password hash cannot be verified."
            ) from exc

        if user is None or not user.is_active or not password_matches:
            raise InvalidCredentialsError("Invalid email or password.")

        return user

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

        existing_user = await self.repository.get_by_email(normalized_email)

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
