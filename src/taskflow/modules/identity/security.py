import uuid
from datetime import UTC, datetime, timedelta
from typing import Any

import jwt
from pwdlib import PasswordHash

from taskflow.core.config import Settings
from taskflow.modules.identity.exceptions import InvalidAccessTokenError

# Reusable password hashing configuration.
password_hash = PasswordHash.recommended()
_JWT_ALGORITHM = "HS256"
_REQUIRED_ACCESS_TOKEN_CLAIMS = ["sub", "iss", "aud", "exp", "iat", "jti"]


def hash_password(password: str) -> str:
    """
    Hash a plaintext password using the recommended password-hashing
    algorithm configuration.
    """
    return password_hash.hash(password)


def verify_password(
    plain_password: str,
    hashed_password: str,
) -> bool:
    """
    Verify a plaintext password against its stored password hash.

    Returns True when the password matches, otherwise False.
    """
    return password_hash.verify(plain_password, hashed_password)


def create_access_token(subject: uuid.UUID, settings: Settings) -> str:
    """Create a signed access token for a user's UUID subject."""
    issued_at = datetime.now(UTC)
    expires_at = issued_at + timedelta(seconds=settings.access_token_lifetime_seconds)
    payload = {
        "sub": str(subject),
        "iss": settings.jwt_issuer,
        "aud": settings.jwt_audience,
        "exp": int(expires_at.timestamp()),
        "iat": int(issued_at.timestamp()),
        "jti": str(uuid.uuid4()),
    }
    return jwt.encode(
        payload,
        settings.jwt_secret_key.get_secret_value(),
        algorithm=_JWT_ALGORITHM,
    )


def decode_access_token(token: str, settings: Settings) -> dict[str, Any]:
    """Validate and return the claims from a TaskFlow access token."""
    try:
        claims = jwt.decode(
            token,
            settings.jwt_secret_key.get_secret_value(),
            algorithms=[_JWT_ALGORITHM],
            issuer=settings.jwt_issuer,
            audience=settings.jwt_audience,
            options={"require": _REQUIRED_ACCESS_TOKEN_CLAIMS},
        )
    except jwt.InvalidTokenError as exc:
        raise InvalidAccessTokenError("Invalid access token.") from exc

    for claim_name in ("sub", "jti"):
        try:
            claim_value = claims[claim_name]
            if not isinstance(claim_value, str):
                raise TypeError
            uuid.UUID(claim_value)
        except (KeyError, TypeError, ValueError, AttributeError) as exc:
            raise InvalidAccessTokenError("Invalid access token.") from exc

    return claims
