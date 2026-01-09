from __future__ import annotations

import re
from urllib.parse import urljoin
from typing import AsyncIterator

from bs4 import BeautifulSoup

from app.infrastructure.scrapers.base import BaseScraper
from app.parsers.cavto_usa import parse_cavto_usa
from app.models.car import Car
from app.utils.http import Http


class CavtoLotsScraper(BaseScraper):
    def __init__(self, http: Http, base_url: str):
        self.http = http
        self.base_url = base_url

    async def search(
        self,
        *,
        budget_min: int | None = None,
        budget_max: int | None = None,
        limit: int = 5,
    ) -> AsyncIterator[Car]:
        search_url = urljoin(self.base_url, "/search/")

        html = await self.http.get_text(search_url)
        soup = BeautifulSoup(html, "lxml")

        cards = soup.select("div.car")
        count = 0

        for card in cards:
            if count >= limit:
                break

            link = card.select_one("a.car_name")
            if not link:
                continue

            href = link.get("href")
            if not href:
                continue

            car_url = urljoin(self.base_url, href)

            price_tag = card.select_one(".car_prices strong")
            price_int = 0
            if price_tag:
                clean = re.sub(r"[^\d]", "", price_tag.get_text())
                price_int = int(clean) if clean else 0

            if budget_min and price_int < budget_min:
                continue
            if budget_max and price_int > budget_max:
                continue

            # --- fetch details ---
            car_html = await self.http.get_text(car_url)
            car = parse_cavto_usa(car_html, car_url)
            car.price_usa = price_tag.get_text(strip=True) if price_tag else None

            yield car
            count += 1
