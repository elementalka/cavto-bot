# app/infrastructure/redis.py
from __future__ import annotations

import redis.asyncio as redis

from app.config import settings


def create_redis() -> redis.Redis:
    # пріоритет — REDIS_URL (як у твоєму .env)
    if settings.redis_url:
        return redis.from_url(
            settings.redis_url,
            decode_responses=False,
        )

    # fallback — host/port/db
    return redis.Redis(
        host=settings.redis_host,
        port=settings.redis_port,
        db=settings.redis_db,
        decode_responses=False,
    )