from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    bot_token: str

    cavto_lots_base: str = "https://c-avto.com.ua"
    cavto_stock_base: str = "http://c-avto.cars.ua"
    start_banner_url: str = "https://i.ibb.co/20WKnqWx/placeholder.jpg"

    google_sheets_credentials: str = "credentials.json"
    google_sheets_name: str = "CAVTO_REQUESTS"
    google_sheets_worksheet: str = "Requests"

    http_timeout_seconds: int = 15
    http_retries: int = 3

    redis_host: str = "localhost"
    redis_port: int = 6379
    redis_db: int = 0

settings = Settings()