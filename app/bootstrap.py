from __future__ import annotations
from dataclasses import dataclass

from app.config import settings
from app.application.services.lot_selector import LotSelectorService
from app.application.services.stock_selector import StockSelectorService
from app.infrastructure.scrapers.cavto_lots import CavtoLotsScraper
from app.infrastructure.scrapers.cavto_stock import CavtoStockScraper
from app.services.google_sheets import GoogleSheetsService
from app.utils.http import Http

from app.infrastructure.redis import create_redis
from app.infrastructure.cache.redis_search_cache import RedisSearchCache


@dataclass(slots=True)
class Container:
    lot_service: LotSelectorService
    stock_service: StockSelectorService
    sheets_service: GoogleSheetsService
    search_cache: RedisSearchCache


def build_container() -> Container:
    http = Http()
    redis = create_redis()

    lot_scraper = CavtoLotsScraper(http, settings.cavto_lots_base)
    stock_scraper = CavtoStockScraper(http, settings.cavto_stock_base)

    return Container(
        lot_service=LotSelectorService(lot_scraper),
        stock_service=StockSelectorService(stock_scraper),
        sheets_service=GoogleSheetsService(),
        search_cache=RedisSearchCache(redis, ttl_seconds=1800),
    )
