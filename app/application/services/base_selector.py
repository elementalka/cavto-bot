# app/application/services/base_selector.py
from __future__ import annotations

from app.application.search.search_cursor import SearchCursor
from app.infrastructure.scrapers.base import BaseScraper
from app.models.car import Car


class BaseSelectorService:
    """
    Базовий сервіс вибірки результатів.

    Контракт:
    - selector робить paging + cursor + dedupe
    - scraper робить HTTP + парсинг + первинну фільтрацію
    """

    MAX_PAGES = 3  # safe default (LOTS / USA)

    def __init__(self, scraper: BaseScraper) -> None:
        self._scraper = scraper

    async def pick_offers(
        self,
        *,
        search_kwargs: dict,
        count: int = 10,
        cursor: SearchCursor | None = None,
    ) -> tuple[list[Car], SearchCursor]:
        if cursor is None:
            cursor = SearchCursor()

        if cursor.exhausted:
            return [], cursor

        results: list[Car] = []

        while len(results) < count and cursor.page <= self.MAX_PAGES:
            async for car in self._scraper.search(
                page=cursor.page,
                **search_kwargs,
            ):
                # DEDUPE — єдине джерело істини
                # external_id може бути None → fallback на url
                raw_key = car.external_id or car.url
                if not raw_key:
                    continue

                # захист від колізій між різними джерелами
                key = f"{car.source}:{raw_key}"

                if key in cursor.seen_urls:
                    continue

                cursor.seen_urls.add(key)
                results.append(car)

                if len(results) >= count:
                    break

            cursor.page += 1

        if cursor.page > self.MAX_PAGES:
            cursor.exhausted = True

        return results, cursor