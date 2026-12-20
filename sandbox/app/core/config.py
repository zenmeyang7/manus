from pydantic_settings import SettingsConfigDict,BaseSettings
from functools import lru_cache


class Settings(BaseSettings):
    log_level :str = "INFO"
    server_timeout_minutes:int = 60

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra = "ignore"
    )

@lru_cache
def get_settings()->Settings:
    return Settings()