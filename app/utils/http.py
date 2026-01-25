# app/utils/http.py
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
        self._rate_limiter = RateLimiter(interval_seconds=1.5)

    async def aclose(self) -> None:
        await self._client.aclose()

    @retry(
        reraise=True,
        stop=stop_after_attempt(settings.http_retries),
        wait=wait_exponential(multiplier=0.7, min=0.7, max=6),
        retry=retry_if_exception_type((httpx.TimeoutException, httpx.TransportError)),
    )
    async def get_text(
        self,
        url: str,
        *,
        params: dict | None = None,
        referer: str | None = None,
    ) -> str:
        domain = urlparse(url).netloc
        await self._rate_limiter.wait(domain)

        headers = {}
        if referer:
            headers["Referer"] = referer

        response = await self._client.get(url, params=params, headers=headers or None)
        response.raise_for_status()
        return response.text
