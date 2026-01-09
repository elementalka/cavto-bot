from __future__ import annotations

from typing import List

from app.infrastructure.scrapers.cavto_stock import CavtoStockScraper
from app.models.car import Car


class StockSelectorService:
    """
    Сервіс підбору авто в наявності (Україна).

    Відповідальність:
    - прокинути бюджет + модель у scraper
    - зібрати async-результати
    - повернути список Car
    """

    def __init__(self, scraper: CavtoStockScraper) -> None:
        self._scraper = scraper

    async def pick_offers(
        self,
        *,
        budget: dict,
        model: str | None = None,
        count: int = 10,
    ) -> List[Car]:
        cars: List[Car] = []

        async for car in self._scraper.search(
            budget_min=budget.get("min"),
            budget_max=budget.get("max"),
            model=model,
            limit=count,
        ):
            cars.append(car)

            if len(cars) >= count:
                break

        return cars
