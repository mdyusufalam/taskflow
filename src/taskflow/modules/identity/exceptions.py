class InvalidCredentialsError(Exception):
    """Raised when credentials are invalid or the account is inactive."""


class InvalidStoredPasswordHashError(Exception):
    """Raised when a user's stored password hash cannot be verified."""


class InvalidAccessTokenError(Exception):
    """Raised when an access token is malformed or fails validation."""
