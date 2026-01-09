from __future__ import annotations
from abc import ABC, abstractmethod
from typing import AsyncIterator

from app.models.car import Car


class BaseScraper(ABC):
    @abstractmethod
    async def search(
        self,
        *,
        budget_min: int | None = None,
        budget_max: int | None = None,
        limit: int = 5,
    ) -> AsyncIterator[Car]:
        ...
