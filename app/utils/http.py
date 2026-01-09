from __future__ import annotations

from urllib.parse import urlparse

import httpx
from tenacity import retry, stop_after_attempt, wait_exponential, retry_if_exception_type

from app.config import settings
from app.services.common import HEADERS as DEFAULT_HEADERS
from app.utils.rate_limiter import RateLimiter


class Http:
    def __init__(self) -> None:
        self._client = httpx.AsyncClient(
            timeout=httpx.Timeout(settings.http_timeout_seconds),
            headers=DEFAULT_HEADERS,
            follow_redirects=True,
        )
        # rate-limit: ~1 запит на 1.5 сек для кожного домену
        self._rate_limiter = RateLimiter(interval_seconds=1.5)

    async def aclose(self) -> None:
        await self._client.aclose()

    async def __aenter__(self) -> "Http":
        return self

    async def __aexit__(self, exc_type, exc, tb) -> None:
        await self.aclose()

    @retry(
        reraise=True,
        stop=stop_after_attempt(settings.http_retries),
        wait=wait_exponential(multiplier=0.7, min=0.7, max=6),
        retry=retry_if_exception_type(
            (
                httpx.TimeoutException,
                httpx.TransportError,
            )
        ),
    )
    async def get_text(self, url: str, *, referer: str | None = None) -> str:
        # --- rate limit per domain ---
        domain = urlparse(url).netloc
        await self._rate_limiter.wait(domain)

        headers = {}
        if referer:
            headers["Referer"] = referer

        response = await self._client.get(url, headers=headers)
        response.raise_for_status()
        return response.text
