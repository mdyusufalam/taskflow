from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Settings for the Taskflow application."""

    model_config = SettingsConfigDict(
        env_file=".env", env_file_encoding="utf-8", extra="ignore"
    )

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

    # # Logging settings
    # log_level: str = "INFO"
    # log_format: str = "json"

    # # OpenTelemetry settings
    # otel_collector_endpoint: str = "http://otel-collector:4317"
    # otel_service_name: str = "taskflow-service"
