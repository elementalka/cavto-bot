from __future__ import annotations

import re
from urllib.parse import urljoin
from typing import AsyncIterator

from bs4 import BeautifulSoup

from app.infrastructure.scrapers.base import BaseScraper
from app.parsers.cavto_ua import parse_cavto_ua
from app.models.car import Car
from app.utils.http import Http


class CavtoStockScraper(BaseScraper):
    def __init__(self, http: Http, base_url: str):
        self.http = http
        self.base_url = base_url

    async def search(
        self,
        *,
        budget_min: int | None = None,
        budget_max: int | None = None,
        model: str | None = None,
        limit: int = 5,
    ) -> AsyncIterator[Car]:
        html = await self.http.get_text(self.base_url)
        soup = BeautifulSoup(html, "lxml")

        cards = soup.select(".ui.car.card")
        count = 0

        for card in cards:
            if count >= limit:
                break

            header = card.select_one("a.header")
            if not header:
                continue

            title = header.get_text(strip=True)
            if model and model.lower() not in title.lower():
                continue

            href = header.get("href")
            if not href:
                continue

            car_url = urljoin(self.base_url, href)

            price_tag = card.select_one(".ui.header.red")
            price_int = 0
            if price_tag:
                clean = re.sub(r"[^\d]", "", price_tag.get_text())
                price_int = int(clean) if clean else 0

            if budget_min and price_int < budget_min:
                continue
            if budget_max and price_int > budget_max:
                continue

            car_html = await self.http.get_text(car_url)
            car = parse_cavto_ua(car_html, car_url)
            if not car.price_ua and price_tag:
                car.price_ua = price_tag.get_text(strip=True)
            yield car
            count += 1
