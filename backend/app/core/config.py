from functools import lru_cache
from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    APP_NAME: str = "IoT Device Repair Management API"
    API_V1_PREFIX: str = "/api/v1"
    TZ: str = "Asia/Jakarta"

    # Database & PostgreSQL Pool Guardrail (shared homelab max_connections=60)
    DATABASE_URL: str = "sqlite:///./dev.db"
    PG_POOL_MIN: int = 1
    PG_POOL_MAX: int = 5

    # Auth / JWT
    SECRET_KEY: str = "dev-insecure-secret-key-change-in-production-32bytes"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 480

    # Photo storage: auto (prefer Aaron MinIO, fallback local), aaron, or local
    PHOTO_STORAGE: str = "./storage/repair-photos"
    PHOTO_STORAGE_MODE: str = "auto"
    MAX_PHOTO_SIZE_MB: int = 10

    # Aaron Core v3.5 Homelab Integration
    AARON_CORE_URL: str = "http://aaron-core:8090"
    AARON_API_KEY: str = ""
    AARON_MINIO_BUCKET: str = "images"
    AARON_MQTT_PREFIX: str = "aaron/perbaikan-iot"
    AARON_HTTP_TIMEOUT: float = 5.0

    # Webhook Security (X-Webhook-Secret from Aaron Brain)
    WEBHOOK_SECRET: str = ""

    CORS_ORIGINS: str = (
        "http://perbaikan-iot.homelab,https://repair.homelabfa.online,"
        "http://localhost:3000,http://localhost:3106,http://localhost:8085"
    )

    DEFAULT_ADMIN_USERNAME: str = "admin"
    DEFAULT_ADMIN_PASSWORD: str = "ChangeMe123!"
    SEED_SAMPLE_DATA: bool = False

    @property
    def sqlalchemy_database_url(self) -> str:
        url = self.DATABASE_URL.strip()
        if url.startswith("postgresql://"):
            return url.replace("postgresql://", "postgresql+psycopg://", 1)
        if url.startswith("postgres://"):
            return url.replace("postgres://", "postgresql+psycopg://", 1)
        return url

    @property
    def aaron_configured(self) -> bool:
        return bool(self.AARON_CORE_URL.strip() and self.AARON_API_KEY.strip())

    @property
    def cors_origins_list(self) -> list[str]:
        return [origin.strip() for origin in self.CORS_ORIGINS.split(",") if origin.strip()]

    @property
    def photo_storage_path(self) -> Path:
        path = Path(self.PHOTO_STORAGE)
        path.mkdir(parents=True, exist_ok=True)
        return path

    @property
    def max_photo_bytes(self) -> int:
        return self.MAX_PHOTO_SIZE_MB * 1024 * 1024


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
