from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")
    env: str = "dev"
    database_url: str = "postgresql+psycopg://meridian:meridian@localhost:5432/meridian"
    redis_url: str = "redis://localhost:6379/0"
    jwt_secret: str = "change-me"

settings = Settings()
