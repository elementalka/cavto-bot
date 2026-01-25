# app/config.py
from __future__ import annotations

from pydantic import AliasChoices, Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    # читаємо .env, ігноруємо зайве, не чутливі до регістру змінні
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    # =========================
    # Telegram
    # =========================
    bot_token: str = Field(validation_alias=AliasChoices("BOT_TOKEN", "bot_token"))

    # =========================
    # Sources / URLs
    # =========================
    cavto_lots_base: str = Field(
        default="https://c-avto.com.ua",
        validation_alias=AliasChoices("CAVTO_LOTS_BASE", "cavto_lots_base"),
    )
    cavto_stock_base: str = Field(
        default="http://c-avto.cars.ua",
        validation_alias=AliasChoices("CAVTO_STOCK_BASE", "cavto_stock_base"),
    )
    start_banner_url: str = Field(
        default="https://i.ibb.co/Nn2DLg9k/back.jpg",
        validation_alias=AliasChoices("START_BANNER_URL", "start_banner_url"),
    )

    # =========================
    # Google Sheets
    # =========================
    google_sheets_credentials: str = Field(
        default="credentials.json",
        validation_alias=AliasChoices("GOOGLE_SHEETS_CREDENTIALS", "google_sheets_credentials"),
    )
    google_sheets_name: str = Field(
        default="CAVTO_REQUESTS",
        validation_alias=AliasChoices("GOOGLE_SHEETS_NAME", "google_sheets_name"),
    )
    google_sheets_worksheet: str = Field(
        default="Requests",
        validation_alias=AliasChoices("GOOGLE_SHEETS_WORKSHEET", "google_sheets_worksheet"),
    )

    # =========================
    # HTTP
    # =========================
    http_timeout_seconds: int = Field(
        default=15,
        validation_alias=AliasChoices("HTTP_TIMEOUT_SECONDS", "http_timeout_seconds"),
    )
    http_retries: int = Field(
        default=3,
        validation_alias=AliasChoices("HTTP_RETRIES", "http_retries"),
    )

    # =========================
    # Redis
    # =========================
    # Основний спосіб (як у твоєму .env): REDIS_URL=redis://localhost:6379/0
    redis_url: str | None = Field(
        default=None,
        validation_alias=AliasChoices("REDIS_URL", "redis_url"),
    )

    # Fallback (на випадок якщо захочеш без redis_url)
    redis_host: str = Field(
        default="localhost",
        validation_alias=AliasChoices("REDIS_HOST", "redis_host"),
    )
    redis_port: int = Field(
        default=6379,
        validation_alias=AliasChoices("REDIS_PORT", "redis_port"),
    )
    redis_db: int = Field(
        default=0,
        validation_alias=AliasChoices("REDIS_DB", "redis_db"),
    )


settings = Settings()