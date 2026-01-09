from __future__ import annotations

import json
import uuid
from typing import Sequence

from redis.asyncio import Redis
from pydantic import TypeAdapter

from app.models.car import Car
from app.application.ports.search_cache import SearchCache


class RedisSearchCache(SearchCache):
    def __init__(self, redis: Redis, *, ttl_seconds: int = 1800) -> None:
        self._redis = redis
        self._ttl = ttl_seconds
        self._adapter = TypeAdapter(list[Car])

    def _key(self, search_id: str) -> str:
        return f"search:{search_id}"

    async def store(self, cars: Sequence[Car]) -> str:
        search_id = uuid.uuid4().hex
        payload = self._adapter.dump_json(list(cars))
        await self._redis.set(
            self._key(search_id),
            payload,
            ex=self._ttl,
        )
        return search_id

    async def get(self, search_id: str) -> list[Car] | None:
        raw = await self._redis.get(self._key(search_id))
        if not raw:
            return None
        return self._adapter.validate_json(raw)

    async def delete(self, search_id: str) -> None:
        await self._redis.delete(self._key(search_id))
