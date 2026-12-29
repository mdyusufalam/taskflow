import pytest
from pydantic import SecretStr, ValidationError

from taskflow.core.config import Settings

TEST_JWT_SECRET = "taskflow-config-unit-test-signing-key-32-bytes-long"


def test_settings_accept_explicit_jwt_configuration():
    settings = Settings(
        _env_file=None,
        jwt_secret_key=SecretStr(TEST_JWT_SECRET),
    )

    assert settings.jwt_issuer == "taskflow"
    assert settings.jwt_audience == "taskflow-api"
    assert settings.access_token_lifetime_seconds == 900
    assert "SecretStr('**********')" in repr(settings.jwt_secret_key)


def test_settings_reject_missing_jwt_secret(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.delenv("JWT_SECRET_KEY", raising=False)

    with pytest.raises(ValidationError, match="jwt_secret_key"):
        Settings(_env_file=None)


def test_settings_reject_short_jwt_secret():
    with pytest.raises(ValidationError, match="at least 32 bytes"):
        Settings(_env_file=None, jwt_secret_key=SecretStr("too-short"))


def test_settings_reject_nonpositive_token_lifetime():
    with pytest.raises(ValidationError):
        Settings(
            _env_file=None,
            jwt_secret_key=SecretStr(TEST_JWT_SECRET),
            access_token_lifetime_seconds=0,
        )
