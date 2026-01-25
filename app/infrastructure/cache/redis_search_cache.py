from __future__ import annotations

import uuid
from typing import Sequence

from redis.asyncio import Redis
from pydantic import TypeAdapter

from app.application.ports.search_cache import SearchCache
from app.models.car import Car


class RedisSearchCache(SearchCache):
    def __init__(self, redis: Redis, *, ttl_seconds: int = 1800) -> None:
        self._redis = redis
        self._ttl = ttl_seconds
        self._adapter = TypeAdapter(list[Car])

    def _key(self, search_id: str) -> str:
        return f"search:{search_id}"

    async def store(self, cars: Sequence[Car]) -> str:
        search_id = uuid.uuid4().hex
        await self.store_with_id(search_id, cars)
        return search_id

    async def store_with_id(self, search_id: str, cars: Sequence[Car]) -> None:
        payload = self._adapter.dump_json(list(cars))
        await self._redis.set(
            self._key(search_id),
            payload,
            ex=self._ttl,
        )

    async def get(self, search_id: str) -> list[Car]:
        raw = await self._redis.get(self._key(search_id))
        if not raw:
            return []
        return self._adapter.validate_json(raw)

    async def delete(self, search_id: str) -> None:
        await self._redis.delete(self._key(search_id))
