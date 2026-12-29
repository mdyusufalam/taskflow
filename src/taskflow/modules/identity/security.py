
from pwdlib import PasswordHash

# Reusable password hashing configuration.
password_hash = PasswordHash.recommended()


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
