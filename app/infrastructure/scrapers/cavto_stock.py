# app/infrastructure/scrapers/cavto_stock.py
from __future__ import annotations

import re
from typing import AsyncIterator
from urllib.parse import urljoin

from bs4 import BeautifulSoup

from app.infrastructure.scrapers.base import BaseScraper
from app.infrastructure.catalogs.cavto_ua_catalog import CavtoUaCatalog
from app.models.car import Car


YEAR_RE = re.compile(r"\b(19|20)\d{2}\b", re.IGNORECASE)
KM_THOUSANDS_RE = re.compile(r"([\d\s]+)\s*(?:тис|тыс)\b", re.IGNORECASE)
KM_PLAIN_RE = re.compile(r"([\d\s]+)\s*(?:км|km)\b", re.IGNORECASE)

USD_RE = re.compile(r"([\d\s]+)\s*\$", re.IGNORECASE)
UAH_RE = re.compile(r"([\d\s]+)\s*(?:грн|₴)\b", re.IGNORECASE)
DIGITS_RE = re.compile(r"[^\d]")
ID_RE = re.compile(r"/(\d+)")


def _tokens(s: str) -> set[str]:
    return set(re.findall(r"[a-z0-9]+", (s or "").lower()))


class CavtoStockScraper(BaseScraper):
    """
    UA stock scraper (c-avto.cars.ua)

    Пошук:
      /?make_id=BRAND_ID&p=PAGE&hide_sold=1

    NOTE:
    - brand -> підтримується
    - model -> НЕ підтримується сайтом (post-filter)
    - budget -> НЕ підтримується сайтом (post-filter)

    ПРАВИЛО ДЛЯ БЮДЖЕТУ:
    - budget_min/budget_max інтерпретуються у валюті budget_currency ('usd' або 'uah')
    - якщо budget_currency не задана -> best effort (допускаємо збіг по будь-якій ціні)
    """

    def __init__(self, http, base_url: str, *, catalog: CavtoUaCatalog) -> None:
        super().__init__(http, base_url)
        self._catalog = catalog

    async def search(
        self,
        *,
        page: int,
        brand: str | None = None,
        model: str | None = None,
        budget_min: int | None = None,
        budget_max: int | None = None,
        budget_currency: str | None = None,  # 'usd' | 'uah' | None
    ) -> AsyncIterator[Car]:
        params: dict[str, str | int] = {
            "p": page,
            "hide_sold": 1,
        }

        brand_id = self._catalog.get_brand_id(brand)
        if brand_id:
            params["make_id"] = brand_id

        html = await self._get("/", params=params)
        soup = BeautifulSoup(html, "lxml")

        cards = soup.select("div.ui.car.card")
        if not cards:
            return

        model_toks = _tokens(model) if model else set()

        for card in cards:
            car = self._parse_card(card)
            if not car:
                continue

            # має бути хоч одна ціна
            if car.price_uah is None and car.price_usd is None:
                continue

            # post-filter: model (м'яко: потрібен хоча б 1 збіг токенів)
            if model_toks:
                hay = f"{car.title or ''} {car.year or ''} {car.fuel or ''} {car.transmission or ''}"
                hay_toks = _tokens(hay)
                if not (model_toks & hay_toks):
                    continue

            # post-filter: budget (тільки у вказаній валюті; якщо не вказано — best effort)
            if (budget_min is not None) or (budget_max is not None):
                if not self._budget_match(
                    car,
                    budget_min=budget_min,
                    budget_max=budget_max,
                    currency=budget_currency,
                ):
                    continue

            yield car

    def _parse_card(self, card) -> Car | None:
        try:
            link = card.select_one("a.header[href]")
            if not link:
                return None

            href = link.get("href", "") or ""
            url = urljoin(self._base_url, href)

            m = ID_RE.search(href)
            external_id = int(m.group(1)) if m else None

            title = link.get_text(" ", strip=True)

            desc_el = card.select_one(".description")
            desc_text = desc_el.get_text(" ", strip=True) if desc_el else ""

            price_text = self._price_text(card)
            full_text = f"{title} {desc_text} {price_text}"

            return Car(
                source="stock",
                title=title,
                url=url,
                external_id=external_id,
                year=self._year(full_text),
                mileage_km=self._km(full_text),
                fuel=self._fuel(full_text),
                transmission=self._transmission(full_text),
                price_usd=self._parse_usd(price_text),
                price_uah=self._parse_uah(price_text),
                images=self._images(card),
            )
        except Exception:
            return None

    def _price_text(self, card) -> str:
        el = card.select_one(".extra.content")
        return el.get_text(" ", strip=True) if el else ""

    def _parse_usd(self, text: str) -> int | None:
        m = USD_RE.search(text or "")
        return int(DIGITS_RE.sub("", m.group(1))) if m else None

    def _parse_uah(self, text: str) -> int | None:
        m = UAH_RE.search(text or "")
        return int(DIGITS_RE.sub("", m.group(1))) if m else None

    def _year(self, text: str) -> int | None:
        m = YEAR_RE.search(text or "")
        return int(m.group()) if m else None

    def _km(self, text: str) -> int | None:
        t = text or ""

        m = KM_THOUSANDS_RE.search(t)
        if m:
            return int(DIGITS_RE.sub("", m.group(1))) * 1000

        m = KM_PLAIN_RE.search(t)
        if m:
            return int(DIGITS_RE.sub("", m.group(1)))

        return None

    def _fuel(self, text: str) -> str | None:
        t = text or ""
        for f in ("Бензин", "Дизель", "Електро", "Гібрид"):
            if f in t:
                return f
        return None

    def _transmission(self, text: str) -> str | None:
        t = text or ""
        if "Автомат" in t:
            return "Автомат"
        if "Механ" in t:
            return "Механіка"
        return None

    def _images(self, card) -> list[str]:
        img = card.select_one(".image img")
        if not img:
            return []
        src = img.get("src") or img.get("data-src") or img.get("data-lazy-src")
        return [urljoin(self._base_url, src)] if src else []

    def _budget_match(
        self,
        car: Car,
        *,
        budget_min: int | None,
        budget_max: int | None,
        currency: str | None,
    ) -> bool:
        def in_range(v: int) -> bool:
            if budget_min is not None and v < budget_min:
                return False
            if budget_max is not None and v > budget_max:
                return False
            return True

        cur = (currency or "").lower().strip()

        if cur == "usd":
            return car.price_usd is not None and in_range(car.price_usd)

        if cur == "uah":
            return car.price_uah is not None and in_range(car.price_uah)

        # best effort, якщо валюта не задана
        ok = False
        if car.price_usd is not None:
            ok = ok or in_range(car.price_usd)
        if car.price_uah is not None:
            ok = ok or in_range(car.price_uah)
        return ok