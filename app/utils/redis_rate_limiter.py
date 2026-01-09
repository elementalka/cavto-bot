import asyncio
import time
import redis.asyncio as redis


class RedisRateLimiter:
    def __init__(self, redis: redis.Redis, interval_seconds: float):
        self.redis = redis
        self.interval = interval_seconds

    async def wait(self, key: str) -> None:
        now = time.time()
        last = await self.redis.get(key)

        if last:
            elapsed = now - float(last)
            if elapsed < self.interval:
                await asyncio.sleep(self.interval - elapsed)

        await self.redis.set(key, now)
