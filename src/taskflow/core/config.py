from pydantic import Field, SecretStr, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Settings for the Taskflow application."""

    model_config = SettingsConfigDict(
        env_file=".env", env_file_encoding="utf-8", extra="ignore"
    )

    # Required in every environment. Generate at least 32 random bytes and
    # provide them through JWT_SECRET_KEY; never supply a code default.
    jwt_secret_key: SecretStr
    jwt_issuer: str = "taskflow"
    jwt_audience: str = "taskflow-api"
    access_token_lifetime_seconds: int = Field(default=900, gt=0)

    # Application settings
    app_name: str = "taskflow"
    app_version: str = "0.1.0"
    app_env: str = ""
    app_debug: bool = False

    # Data base settings
    database_host: str = ""
    database_port: int = 5432
    database_name: str = ""
    database_user: str = ""
    database_password: str = ""

    @field_validator("jwt_secret_key")
    @classmethod
    def validate_jwt_secret_key(cls, value: SecretStr) -> SecretStr:
        secret_bytes = value.get_secret_value().encode("utf-8")
        if len(secret_bytes) < 32:
            raise ValueError(
                "JWT_SECRET_KEY must contain at least 32 bytes; "
                "provide cryptographically random key material."
            )
        return value

    @field_validator("jwt_issuer", "jwt_audience")
    @classmethod
    def validate_jwt_claim_setting(cls, value: str) -> str:
        normalized_value = value.strip()
        if not normalized_value:
            raise ValueError("JWT issuer and audience must not be empty.")
        return normalized_value

    # # Logging settings
    # log_level: str = "INFO"
    # log_format: str = "json"

    # # OpenTelemetry settings
    # otel_collector_endpoint: str = "http://otel-collector:4317"
    # otel_service_name: str = "taskflow-service"
