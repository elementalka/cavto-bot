from __future__ import annotations

import json
from typing import List
from uuid import uuid4

from app.models.car import Car
import redis.asyncio as redis


class RedisSearchCache:
    def __init__(self, redis: redis.Redis, ttl_seconds: int = 1800):
        self.redis = redis
        self.ttl = ttl_seconds

    async def store(self, cars: List[Car]) -> str:
        key = f"search:{uuid4().hex}"
        payload = json.dumps([car.__dict__ for car in cars], ensure_ascii=False)
        await self.redis.setex(key, self.ttl, payload)
        return key

    async def get(self, key: str) -> List[Car]:
        raw = await self.redis.get(key)
        if not raw:
            return []
        data = json.loads(raw)
        return [Car(**item) for item in data]

    async def delete(self, key: str) -> None:
        await self.redis.delete(key)
