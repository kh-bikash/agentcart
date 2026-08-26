from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "AgentCart API"
    environment: str = "development"
    vercel_env: str | None = None
    database_url: str = "sqlite:///./agentcart.db"
    cors_origins: str = "http://localhost:3000"
    razorpay_key_id: str | None = None
    razorpay_key_secret: str | None = None
    razorpay_webhook_secret: str | None = None
    demo_payment_fail_first: bool = True

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    @property
    def razorpay_configured(self) -> bool:
        return bool(self.razorpay_key_id and self.razorpay_key_secret)

    @property
    def is_production(self) -> bool:
        return self.environment.lower() == "production" or (self.vercel_env or "").lower() == "production"


@lru_cache
def get_settings() -> Settings:
    return Settings()
