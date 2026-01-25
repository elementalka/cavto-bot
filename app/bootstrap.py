# app/bootstrap.py
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from redis.asyncio import Redis

from app.application.services.lot_selector import LotSelectorService
from app.application.services.stock_selector import StockSelectorService
from app.config import settings
from app.infrastructure.cache.redis_search_cache import RedisSearchCache
from app.infrastructure.cache.redis_user_phone import RedisUserPhoneStore
from app.infrastructure.catalogs.cavto_catalog import CavtoCatalog
from app.infrastructure.catalogs.cavto_ua_catalog import CavtoUaCatalog
from app.infrastructure.redis import create_redis
from app.infrastructure.scrapers.cavto_lots import CavtoLotsScraper
from app.infrastructure.scrapers.cavto_stock import CavtoStockScraper
from app.services.google_sheets import GoogleSheetsService
from app.utils.http import Http


SEARCH_CACHE_TTL_SECONDS = 1800  # 30 хв


@dataclass(slots=True)
class Container:
    http: Http
    redis: Redis

    lot_service: LotSelectorService
    stock_service: StockSelectorService

    sheets_service: GoogleSheetsService
    search_cache: RedisSearchCache
    user_phone_store: RedisUserPhoneStore


def build_container() -> Container:
    # Якщо Http вміє приймати timeout/retries — краще прокинути.
    # Якщо ні — залишаємо як є, але тоді timeout/retries повинні
    # використовуватись всередині Http або в скраперах.
    http = Http()
    redis = create_redis()

    base_dir = Path(__file__).resolve().parent
    data_dir = base_dir / "data"
    cavto_ua_brands_path = data_dir / "cavto_ua_brands.json"

    # ===============================
    # Catalogs
    # ===============================
    cavto_usa_catalog = CavtoCatalog()
    cavto_ua_catalog = CavtoUaCatalog(path=str(cavto_ua_brands_path))

    # ===============================
    # Scrapers
    # ===============================
    lot_scraper = CavtoLotsScraper(
        http,
        settings.cavto_lots_base,
        catalog=cavto_usa_catalog,
    )
    stock_scraper = CavtoStockScraper(
        http,
        settings.cavto_stock_base,
        catalog=cavto_ua_catalog,
    )

    # ===============================
    # Services
    # ===============================
    lot_service = LotSelectorService(lot_scraper)
    stock_service = StockSelectorService(stock_scraper)

    # ===============================
    # Infrastructure
    # ===============================
    sheets_service = GoogleSheetsService()
    search_cache = RedisSearchCache(redis, ttl_seconds=SEARCH_CACHE_TTL_SECONDS)
    user_phone_store = RedisUserPhoneStore(redis)

    return Container(
        http=http,
        redis=redis,
        lot_service=lot_service,
        stock_service=stock_service,
        sheets_service=sheets_service,
        search_cache=search_cache,
        user_phone_store=user_phone_store,
    )