from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import AnyHttpUrl


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")

    bot_token: str

    cavto_lots_base: AnyHttpUrl = "https://c-avto.com.ua"
    cavto_stock_base: AnyHttpUrl = "http://c-avto.cars.ua"

    start_banner_url: AnyHttpUrl = "https://placehold.co/1200x675/png?text=C+AVTO"

    google_sheets_id: str | None = None
    google_sheets_range: str = "Leads!A1"
    google_service_account_file: str | None = None

    start_banner_url: AnyHttpUrl = "https://placehold.co/1200x675/png?text=C+AVTO"

    google_sheets_id: str | None = None
    google_sheets_range: str = "Leads!A1"
    google_service_account_file: str | None = None

    http_timeout_seconds: int = 15
    http_retries: int = 3


settings = Settings()
