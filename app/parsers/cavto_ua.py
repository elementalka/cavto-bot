from urllib.parse import urljoin
from bs4 import BeautifulSoup

from app.models.car import Car


FUEL_KEYWORDS = {
    "бензин": "Бензин",
    "дизель": "Дизель",
    "diesel": "Дизель",
    "hybrid": "Гібрид",
    "гібрид": "Гібрид",
    "electric": "Електро",
    "електро": "Електро",
}


def _extract_fuel_from_engine(engine: str | None) -> str | None:
    if not engine:
        return None
    text = engine.lower()
    for key, value in FUEL_KEYWORDS.items():
        if key in text:
            return value
    return None


def parse_cavto_ua(html: str, url: str) -> Car:
    soup = BeautifulSoup(html, "html.parser")

    title_el = soup.select_one("h1.car-title") or soup.select_one("h1")
    title = title_el.get_text(strip=True) if title_el else "Невідома модель"

    images = _collect_images(soup, url)

    data: dict[str, str] = {}
    data.update(_parse_table_rows(soup.select(".car-data tr")))
    data.update(_parse_table_rows(soup.select("table tr")))
    data.update(_parse_definition_list(soup.select("dl")))
    data.update(_parse_list_items(soup.select("ul li")))

    engine = _pick_value(data, {
        "двигун",
        "двигатель",
        "об'єм",
        "объем",
        "engine",
    })

    fuel = (
        _pick_value(data, {"паливо", "топливо", "fuel"})
        or _extract_fuel_from_engine(engine)
    )

    extra: dict[str, str] = {}
    for label, value in data.items():
        if label in {"колір", "цвет", "color"}:
            extra["color"] = value
        elif label in {"місто", "город", "city"}:
            extra["city"] = value
        elif label in {"стан", "состояние", "condition"}:
            extra["condition"] = value
        elif label in {"пошкодження", "повреждения", "damage"}:
            extra["damage"] = value

    price_ua = (
        _pick_value(data, {"ціна", "цена", "price"})
        or _text(soup, ".price")
        or _text(soup, ".car-price")
    )

    return Car(
        title=title,
        url=url,
        year=_pick_value(data, {"рік", "год", "рік випуску", "год выпуска", "year"}),
        mileage=_pick_value(data, {"пробіг", "пробег", "mileage"}),
        fuel=fuel,
        engine=engine,
        transmission=_pick_value(
            data,
            {
                "кпп",
                "коробка",
                "тип кпп",
                "коробка передач",
                "transmission",
            },
        ),
        drive=_pick_value(data, {"привід", "привод", "тип привода", "drive"}),
        price_ua=price_ua,
        images=images,
        extra=extra,
    )


def _collect_images(soup: BeautifulSoup, url: str) -> list[str]:
    images: list[str] = []
    selectors = [
        ".gallery img",
        ".swiper img",
        ".slick-slide img",
        ".product-gallery img",
        ".car-photos img",
        "img[data-src]",
        "img[src]",
    ]
    for selector in selectors:
        for img in soup.select(selector):
            src = img.get("data-src") or img.get("src")
            if not src:
                continue
            full = urljoin(url, src)
            if full not in images:
                images.append(full)
    return images


def _parse_table_rows(rows) -> dict[str, str]:
    data: dict[str, str] = {}
    for row in rows:
        name = row.select_one(".name") or row.find("th") or row.find("td")
        value = row.select_one(".value")
        if not value:
            tds = row.find_all("td")
            if len(tds) >= 2:
                name, value = tds[0], tds[1]
        if name and value:
            data[name.get_text(strip=True).lower()] = value.get_text(strip=True)
    return data


def _parse_definition_list(def_lists) -> dict[str, str]:
    data: dict[str, str] = {}
    for dl in def_lists:
        terms = dl.find_all("dt")
        descs = dl.find_all("dd")
        for term, desc in zip(terms, descs):
            data[term.get_text(strip=True).lower()] = desc.get_text(strip=True)
    return data


def _parse_list_items(items) -> dict[str, str]:
    data: dict[str, str] = {}
    for item in items:
        text = item.get_text(" ", strip=True)
        if ":" in text:
            label, value = text.split(":", 1)
            data[label.strip().lower()] = value.strip()
    return data


def _pick_value(data: dict[str, str], keys: set[str]) -> str | None:
    for key in keys:
        value = data.get(key)
        if value:
            return value
    return None


def _text(soup: BeautifulSoup, selector: str) -> str | None:
    el = soup.select_one(selector)
    return el.get_text(strip=True) if el else None
