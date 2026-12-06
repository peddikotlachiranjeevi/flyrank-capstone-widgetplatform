from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "Embeddable Widget Platform API"
    app_env: str = "development"
    database_url: str = "postgresql+psycopg://widget:widget_dev_only@localhost:5432/widgetplatform"
    jwt_secret: str = "local-development-secret-change-before-use"
    access_token_minutes: int = 60
    api_public_base_url: str = "http://localhost:8000"

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )


@lru_cache

def get_settings() -> Settings:
    return Settings()


settings = get_settings()
