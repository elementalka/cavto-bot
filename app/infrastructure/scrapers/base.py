from __future__ import annotations
from abc import ABC, abstractmethod
from typing import Iterable

from app.models.car import Car


class BaseScraper(ABC):
    @abstractmethod
    async def get_car(self, url: str) -> Car:
        raise NotImplementedError

    @abstractmethod
    async def search(self, budget_bucket: str, limit: int = 10) -> Iterable[str]:
        raise NotImplementedError
