from __future__ import annotations

from typing import List

from app.infrastructure.scrapers.cavto_lots import CavtoLotsScraper
from app.models.car import Car


class LotSelectorService:
    """
    Сервіс підбору авто з США (лоти).

    Відповідальність:
    - зібрати async-результати зі scraper
    - обмежити кількість
    - повернути готові Car
    """

    def __init__(self, scraper: CavtoLotsScraper) -> None:
        self._scraper = scraper

    async def pick_offers(
        self,
        *,
        budget: dict,
        count: int = 10,
    ) -> List[Car]:
        cars: List[Car] = []

        async for car in self._scraper.search(
            budget_min=budget.get("min"),
            budget_max=budget.get("max"),
            limit=count,
        ):
            cars.append(car)

            if len(cars) >= count:
                break

        return cars
