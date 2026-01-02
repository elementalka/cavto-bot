from __future__ import annotations
from typing import List

from app.infrastructure.scrapers.cavto_lots import CavtoLotsScraper
from app.models.car import Car


class LotSelectorService:
    def __init__(self, scraper: CavtoLotsScraper) -> None:
        self.scraper = scraper

    async def pick_offers(self, budget_bucket: str, count: int = 3) -> List[Car]:
        offers: List[Car] = []

        async for card in self.scraper.search(budget_bucket=budget_bucket, limit=12):
            # Підтягуємо деталі тільки для перших N, щоб не вантажити сайт
            detailed = await self.scraper.get_car(str(card))
            offers.append(detailed)
            if len(offers) >= count:
                break

        return offers
