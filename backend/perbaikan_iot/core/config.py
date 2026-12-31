from functools import lru_cache
from pathlib import Path
from urllib.parse import quote_plus

from pydantic import model_validator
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

    # Homelab Network & Ports (avoids 3001 Uptime Kuma, 3005 PSM Web, 8000 PAP, 8001 PSM API, 8090 Aaron Core)
    SERVER_LAN_IP: str = ""
    SERVER_TS_IP: str = ""
    APP_PORT: int = 3106
    API_PORT: int = 8106

    # Database & PostgreSQL Pool Guardrail (shared homelab max_connections=60)
    DATABASE_URL: str = ""
    PG_HOST: str = ""
    PG_PORT: int = 5432
    POSTGRES_HOST: str = ""
    POSTGRES_PORT: int = 5432
    POSTGRES_USER: str = ""
    POSTGRES_PASSWORD: str = ""
    PG_USER: str = ""
    PG_PASSWORD: str = ""
    PG_DB: str = "perbaikan_iot"
    PG_POOL_MIN: int = 1
    PG_POOL_MAX: int = 5

    # Optional PERBAIKAN_* overrides when embedded inside Aaron Core (Single Unified API)
    PERBAIKAN_DATABASE_URL: str = ""
    PERBAIKAN_PG_DB: str = ""
    PERBAIKAN_PHOTO_STORAGE: str = ""
    PERBAIKAN_SECRET_KEY: str = ""
    PERBAIKAN_WEBHOOK_SECRET: str = ""
    PERBAIKAN_ADMIN_USER: str = ""
    PERBAIKAN_ADMIN_PASSWORD: str = ""

    # Auth / JWT
    SECRET_KEY: str = "dev-insecure-secret-key-change-in-production-32bytes"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 480

    # Photo storage: auto (prefer Aaron MinIO, fallback local), aaron, or local
    PHOTO_STORAGE: str = "./storage/repair-photos"
    PHOTO_STORAGE_MODE: str = "auto"
    MAX_PHOTO_SIZE_MB: int = 10
    MINIO_PORT: int = 9000

    # Mosquitto MQTT Transport (Homelab)
    MQTT_BROKER_HOST: str = "mosquitto"
    MQTT_PORT: int = 1883
    MQTT_USER: str = ""
    MQTT_PASSWORD: str = ""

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

    @model_validator(mode="after")
    def _apply_embedded_overrides(self) -> "Settings":
        if self.PERBAIKAN_PG_DB.strip():
            self.PG_DB = self.PERBAIKAN_PG_DB.strip()
        if self.PERBAIKAN_PHOTO_STORAGE.strip():
            self.PHOTO_STORAGE = self.PERBAIKAN_PHOTO_STORAGE.strip()
        if self.PERBAIKAN_SECRET_KEY.strip():
            self.SECRET_KEY = self.PERBAIKAN_SECRET_KEY.strip()
        if self.PERBAIKAN_WEBHOOK_SECRET.strip():
            self.WEBHOOK_SECRET = self.PERBAIKAN_WEBHOOK_SECRET.strip()
        if self.PERBAIKAN_ADMIN_USER.strip():
            self.DEFAULT_ADMIN_USERNAME = self.PERBAIKAN_ADMIN_USER.strip()
        if self.PERBAIKAN_ADMIN_PASSWORD.strip():
            self.DEFAULT_ADMIN_PASSWORD = self.PERBAIKAN_ADMIN_PASSWORD.strip()
        return self

    @property
    def sqlalchemy_database_url(self) -> str:
        url = (self.PERBAIKAN_DATABASE_URL or self.DATABASE_URL).strip()
        if url:
            if url.startswith("postgresql://"):
                return url.replace("postgresql://", "postgresql+psycopg://", 1)
            if url.startswith("postgres://"):
                return url.replace("postgres://", "postgresql+psycopg://", 1)
            return url

        pg_host = (self.PG_HOST or self.POSTGRES_HOST).strip()
        pg_port = self.PG_PORT if self.PG_HOST.strip() else self.POSTGRES_PORT
        pg_user = (self.POSTGRES_USER or self.PG_USER).strip()
        pg_password = self.POSTGRES_PASSWORD or self.PG_PASSWORD
        if pg_host and pg_user and pg_password:
            return (
                f"postgresql+psycopg://{quote_plus(pg_user)}:{quote_plus(pg_password)}"
                f"@{pg_host}:{pg_port}/{self.PG_DB.strip()}"
            )

        return "sqlite:///./dev.db"

    @property
    def aaron_configured(self) -> bool:
        return bool(self.AARON_CORE_URL.strip() and self.AARON_API_KEY.strip())

    @property
    def cors_origins_list(self) -> list[str]:
        origins = [origin.strip() for origin in self.CORS_ORIGINS.split(",") if origin.strip()]
        if self.SERVER_LAN_IP.strip():
            origins.append(f"http://{self.SERVER_LAN_IP.strip()}:{self.APP_PORT}")
        if self.SERVER_TS_IP.strip():
            origins.append(f"http://{self.SERVER_TS_IP.strip()}:{self.APP_PORT}")
        return list(dict.fromkeys(origins))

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
