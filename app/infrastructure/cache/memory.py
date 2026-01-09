from __future__ import annotations
from typing import Dict, List
from uuid import uuid4

from app.models.car import Car


class SearchCache:
    def __init__(self):
        self._storage: Dict[str, List[Car]] = {}

    def store(self, cars: List[Car]) -> str:
        key = uuid4().hex
        self._storage[key] = cars
        return key

    def get(self, key: str) -> List[Car]:
        return self._storage.get(key, [])

    def delete(self, key: str) -> None:
        self._storage.pop(key, None)
