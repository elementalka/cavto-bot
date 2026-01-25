# app/infrastructure/scrapers/cavto_lots.py
from __future__ import annotations

import re
from typing import Any, AsyncIterator
from urllib.parse import urljoin

from bs4 import BeautifulSoup

from app.infrastructure.catalogs.cavto_catalog import CavtoCatalog
from app.infrastructure.scrapers.base import BaseScraper
from app.models.car import Car

PRICE_RE = re.compile(r"[^\d]")
MILES_RE = re.compile(r"[^\d]")
ID_RE = re.compile(r"-(\d+)\.htm$")


def _tokens(s: str) -> set[str]:
    return set(re.findall(r"[a-z0-9]+", (s or "").lower()))


class CavtoLotsScraper(BaseScraper):
    def __init__(self, *args, catalog: CavtoCatalog, **kwargs) -> None:
        super().__init__(*args, **kwargs)
        self._catalog = catalog

    async def search(
        self,
        *,
        page: int,
        brand: str | None = None,
        model: str | None = None,
        usa_price_min: int | None = None,
        usa_price_max: int | None = None,
        **_: Any,
    ) -> AsyncIterator[Car]:
        pmin = usa_price_min if usa_price_min is not None else 0
        pmax = usa_price_max if usa_price_max is not None else 10_000_000

        base_params = self._build_params(
            brand=brand,
            usa_price_min=pmin,
            usa_price_max=pmax,
        )

        soup = await self._fetch_page_soup(page=page, params=base_params)
        if soup is None:
            return

        cards = self._select_cards(soup)
        if not cards:
            return

        model_toks = _tokens(model) if model and model not in {"-", "—"} else set()

        for card in cards:
            car = self._parse_card(card)
            if not car:
                continue

            if model_toks:
                hay = " ".join(
                    [
                        car.title or "",
                        str(car.year or ""),
                        car.fuel or "",
                        car.engine or "",
                        car.transmission or "",
                        car.drive or "",
                    ]
                )
                if not (model_toks & _tokens(hay)):
                    continue

            yield car

    async def _fetch_page_soup(self, *, page: int, params: dict[str, str]) -> BeautifulSoup | None:
        # page=1 майже завжди /search/
        if page <= 1:
            html = await self._get("/search/", params=params, referer=f"{self._base_url}/search/")
            return BeautifulSoup(html, "lxml")

        # На практиці трапляються різні форми пагінації — пробуємо кілька
        candidates: list[tuple[str, dict[str, Any]]] = [
            (f"/search/{int(page)}.page", dict(params)),
            (f"/search/{int(page)}.page/", dict(params)),
            ("/search/", {**params, "p": int(page)}),
            ("/search/", {**params, "page": int(page)}),
        ]

        referer = f"{self._base_url}/search/"
        for path, p in candidates:
            try:
                html = await self._get(path, params=p, referer=referer)
            except Exception:
                continue

            soup = BeautifulSoup(html, "lxml")
            cards = self._select_cards(soup)
            if cards:
                return soup

        return None

    def _build_params(
        self,
        *,
        brand: str | None,
        usa_price_min: int,
        usa_price_max: int,
    ) -> dict[str, str]:
        params: dict[str, str] = {"p_usa": f"{usa_price_min},{usa_price_max}"}

        brand_id = self._catalog.get_usa_brand_id(brand) if brand else None
        if brand_id:
            params[f"ma[{brand_id}]"] = ""

        return params

    def _select_cards(self, soup: BeautifulSoup):
        candidates = [
            "#cars .car",
            "div.prods#cars div.car",
            "div#cars div.car",
            "div.cars div.car",
        ]
        for css in candidates:
            cards = soup.select(css)
            if cards:
                return cards
        return []

    def _parse_card(self, card) -> Car | None:
        try:
            link = card.select_one("a.car_link")
            if not link:
                return None

            href = (link.get("href", "") or "").strip()
            if not href:
                return None

            url = urljoin(self._base_url, href)

            m = ID_RE.search(href)
            external_id = int(m.group(1)) if m else None

            title = self._text(card, "a.car_name") or "Unknown"

            year = self._int(card.select_one(".car_year"))
            mileage_km = self._miles_to_km(card.select_one(".car_odom"))

            prices = card.select(".car_prices strong")
            price_usd = self._price(prices[0].get_text(strip=True)) if prices else None
            price_market = self._price(prices[1].get_text(strip=True)) if len(prices) > 1 else None

            profit = (
                price_market - price_usd
                if price_usd is not None and price_market is not None
                else None
            )

            return Car(
                source="usa",
                title=title,
                url=url,
                external_id=external_id,
                year=year,
                mileage_km=mileage_km,
                fuel=self._text(card, ".car_fuel"),
                engine=self._text(card, ".car_eng"),
                transmission=self._text(card, ".car_trans"),
                drive=self._text(card, ".car_drive"),
                price_usd=price_usd,
                price_market_usd=price_market,
                profit_usd=profit,
                images=self._images(card),
            )
        except Exception:
            return None

    def _price(self, text: str) -> int | None:
        digits = PRICE_RE.sub("", text or "")
        return int(digits) if digits else None

    def _int(self, el) -> int | None:
        if not el:
            return None
        t = (el.get_text(strip=True) or "").strip()
        return int(t) if t.isdigit() else None

    def _miles_to_km(self, el) -> int | None:
        if not el:
            return None
        miles = MILES_RE.sub("", (el.get_text(strip=True) or ""))
        if not miles:
            return None
        return int(int(miles) * 1.60934)

    def _text(self, card, selector: str) -> str | None:
        el = card.select_one(selector)
        if not el:
            return None
        t = el.get_text(strip=True)
        return t if t else None

    def _images(self, card) -> list[str]:
        img = card.select_one("a.car_img img")
        if not img:
            return []
        src = img.get("src")
        return [urljoin(self._base_url, src)] if src else []