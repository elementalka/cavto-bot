import asyncio
import time
from collections import defaultdict


class RateLimiter:
    def __init__(self, interval_seconds: float):
        self.interval = interval_seconds
        self._last_call: dict[str, float] = defaultdict(float)
        self._locks: dict[str, asyncio.Lock] = defaultdict(asyncio.Lock)

    async def wait(self, key: str) -> None:
        async with self._locks[key]:
            now = time.monotonic()
            elapsed = now - self._last_call[key]
            if elapsed < self.interval:
                await asyncio.sleep(self.interval - elapsed)
            self._last_call[key] = time.monotonic()
