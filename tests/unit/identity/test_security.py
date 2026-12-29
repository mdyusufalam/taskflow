import uuid
from datetime import UTC, datetime, timedelta

import jwt
import pytest
from pwdlib.exceptions import UnknownHashError
from pydantic import SecretStr

from taskflow.core.config import Settings
from taskflow.modules.identity.exceptions import InvalidAccessTokenError
from taskflow.modules.identity.security import (
    create_access_token,
    decode_access_token,
    hash_password,
    verify_password,
)

TEST_JWT_SECRET = "taskflow-unit-test-only-signing-key-material-32-bytes"


def make_settings(**overrides: object) -> Settings:
    values: dict[str, object] = {
        "jwt_secret_key": SecretStr(TEST_JWT_SECRET),
    }
    values.update(overrides)
    return Settings(_env_file=None, **values)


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

    with pytest.raises(UnknownHashError):
        verify_password(password, "this-is-not-a-valid-hash")


def test_access_token_generation_and_validation():
    settings = make_settings()
    user_id = uuid.uuid4()

    token = create_access_token(user_id, settings)
    claims = decode_access_token(token, settings)

    assert claims["sub"] == str(user_id)
    assert claims["iss"] == settings.jwt_issuer
    assert claims["aud"] == settings.jwt_audience
    assert claims["exp"] > claims["iat"]
    assert str(uuid.UUID(claims["jti"])) == claims["jti"]
    assert jwt.get_unverified_header(token)["alg"] == "HS256"


@pytest.mark.parametrize("missing_claim", ["sub", "iss", "aud", "exp", "iat", "jti"])
def test_access_token_rejects_missing_required_claim(missing_claim: str):
    settings = make_settings()
    now = datetime.now(UTC)
    claims = {
        "sub": str(uuid.uuid4()),
        "iss": settings.jwt_issuer,
        "aud": settings.jwt_audience,
        "exp": int((now + timedelta(minutes=5)).timestamp()),
        "iat": int(now.timestamp()),
        "jti": str(uuid.uuid4()),
    }
    del claims[missing_claim]
    token = jwt.encode(
        claims,
        settings.jwt_secret_key.get_secret_value(),
        algorithm="HS256",
    )

    with pytest.raises(InvalidAccessTokenError):
        decode_access_token(token, settings)


def test_access_token_rejects_expired_token():
    settings = make_settings()
    now = datetime.now(UTC)
    claims = {
        "sub": str(uuid.uuid4()),
        "iss": settings.jwt_issuer,
        "aud": settings.jwt_audience,
        "exp": int((now - timedelta(minutes=1)).timestamp()),
        "iat": int((now - timedelta(minutes=2)).timestamp()),
        "jti": str(uuid.uuid4()),
    }
    token = jwt.encode(
        claims,
        settings.jwt_secret_key.get_secret_value(),
        algorithm="HS256",
    )

    with pytest.raises(InvalidAccessTokenError):
        decode_access_token(token, settings)


def test_access_token_rejects_invalid_signature():
    settings = make_settings()
    other_settings = make_settings(
        jwt_secret_key=SecretStr("different-unit-test-key-material-32-bytes-long")
    )
    token = create_access_token(uuid.uuid4(), other_settings)

    with pytest.raises(InvalidAccessTokenError):
        decode_access_token(token, settings)


def test_access_token_rejects_wrong_issuer():
    settings = make_settings(jwt_issuer="different-issuer")
    token_settings = make_settings(jwt_issuer="taskflow")
    token = create_access_token(uuid.uuid4(), token_settings)

    with pytest.raises(InvalidAccessTokenError):
        decode_access_token(token, settings)


def test_access_token_rejects_wrong_audience():
    settings = make_settings(jwt_audience="different-audience")
    token_settings = make_settings(jwt_audience="taskflow-api")
    token = create_access_token(uuid.uuid4(), token_settings)

    with pytest.raises(InvalidAccessTokenError):
        decode_access_token(token, settings)


def test_access_token_rejects_malformed_token():
    with pytest.raises(InvalidAccessTokenError):
        decode_access_token("not-a-jwt", make_settings())
