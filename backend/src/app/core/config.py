from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str = "postgresql+psycopg://intake:intake@localhost:5432/intake"
    docs_enabled: bool = True
    log_level: str = "INFO"
    cors_origins: str = "http://localhost"
    ai_provider: str = "rule_based"
    ai_fallback_to_rule_based: bool = True

    @property
    def cors_origin_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]


settings = Settings()
