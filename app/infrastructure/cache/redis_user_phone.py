# app/infrastructure/cache/redis_user_phone.py
from redis.asyncio import Redis


class RedisUserPhoneStore:
    def __init__(self, redis: Redis):
        self._redis = redis

    def _key(self, user_id: int) -> str:
        return f"user:phone:{user_id}"

    async def set(self, user_id: int, phone: str) -> None:
        await self._redis.set(self._key(user_id), phone)

    async def get(self, user_id: int) -> str | None:
        value = await self._redis.get(self._key(user_id))
        return value.decode() if value else None
