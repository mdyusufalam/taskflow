
import pytest

from taskflow.modules.identity.security import (
    hash_password,
    verify_password,
)


def test_hash_password_returns_hash():
    password = "StrongPassword123!"

    hashed_password = hash_password(password)

    assert hashed_password != password
    assert hashed_password.startswith("$argon2id$")


def test_same_password_generates_different_hashes():
    password = "StrongPassword123!"

    first_hash = hash_password(password)
    second_hash = hash_password(password)

    assert first_hash != second_hash


def test_verify_password_with_correct_password():
    password = "StrongPassword123!"
    hashed_password = hash_password(password)

    assert verify_password(password, hashed_password) is True


def test_verify_password_with_incorrect_password():
    password = "StrongPassword123!"
    hashed_password = hash_password(password)

    assert verify_password("WrongPassword123!", hashed_password) is False


def test_verify_password_with_malformed_hash():
    password = "StrongPassword123!"

    with pytest.raises(Exception):
        verify_password(password, "this-is-not-a-valid-hash")
