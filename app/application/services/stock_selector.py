from __future__ import annotations

from typing import List

from app.infrastructure.scrapers.cavto_stock import CavtoStockScraper
from app.models.car import Car


class StockSelectorService:
    def __init__(self, scraper: CavtoStockScraper) -> None:
        self.scraper = scraper

    async def pick_offers(self, budget_bucket: str, count: int = 3) -> List[Car]:
        offers: List[Car] = []

        async for url in self.scraper.search(budget_bucket=budget_bucket, limit=12):
            detailed = await self.scraper.get_car(str(url))
            offers.append(detailed)
            if len(offers) >= count:
                break

        return offers
