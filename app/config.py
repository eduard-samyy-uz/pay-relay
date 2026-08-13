from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "pay-relay"
    debug: bool = False
    api_key: str = "dev-api-key-change-me"
    database_url: str = "postgresql+asyncpg://pay:pay@localhost:5432/pay_relay"
    rabbitmq_url: str = "amqp://guest:guest@localhost:5672/"
    payments_queue: str = "payments.new"
    payments_dlq: str = "payments.dlq"
    outbox_poll_interval: float = 1.0
    webhook_max_attempts: int = 3
    webhook_backoff_base: float = 1.0


settings = Settings()
