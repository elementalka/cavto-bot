# app/infrastructure/scrapers/base.py
from __future__ import annotations

import logging
from abc import ABC, abstractmethod
from typing import AsyncIterator, Any

from app.models.car import Car
from app.utils.http import Http


log = logging.getLogger("scraper")


class BaseScraper(ABC):
    """
    Базовий scraper.

    ВІДПОВІДАЛЬНІСТЬ:
    - HTTP-запити
    - побудова URL
    - парсинг HTML → Car
    - НЕ містить бізнес-логіки

    ВАЖЛИВО:
    - scraper не фільтрує модель / бюджет
    - scraper не знає FSM / flow
    - scraper приймає довільні search_kwargs
    """

    def __init__(self, http: Http, base_url: str) -> None:
        self._http = http
        self._base_url = base_url.rstrip("/")

    # =====================================================
    # HTTP
    # =====================================================

    async def _get(
        self,
        path: str,
        *,
        params: dict[str, Any] | None = None,
        referer: str | None = None,
    ) -> str:
        """
        Виконує GET-запит з retry / rate-limit.

        :param path: шлях (/ або /search/)
        :param params: query params
        :param referer: HTTP Referer
        """
        url = f"{self._base_url}{path}"

        try:
            return await self._http.get_text(
                url,
                params=params,
                referer=referer,
            )
        except Exception:
            log.exception(
                "HTTP error in scraper",
                extra={
                    "url": url,
                    "params": params,
                    "scraper": self.__class__.__name__,
                },
            )
            raise

    # =====================================================
    # SEARCH CONTRACT
    # =====================================================

    @abstractmethod
    async def search(
        self,
        *,
        page: int,
        **search_kwargs: Any,
    ) -> AsyncIterator[Car]:
        """
        Основний контракт пошуку.

        :param page: номер сторінки (paging керується selector-ом)
        :param search_kwargs: довільні параметри (brand, model, prices, etc.)

        ПОВИНЕН:
        - yield Car
        - НЕ кидати помилки на відсутні фільтри
        """
        ...
