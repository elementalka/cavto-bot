from __future__ import annotations
from abc import ABC, abstractmethod
from typing import Sequence
from app.models.car import Car


class SearchCache(ABC):
    @abstractmethod
    async def store(self, cars: Sequence[Car]) -> str: ...

    @abstractmethod
    async def get(self, search_id: str) -> list[Car] | None: ...

    @abstractmethod
    async def delete(self, search_id: str) -> None: ...
