from bs4 import BeautifulSoup
from app.models.car import Car


FUEL_KEYWORDS = {
    "бензин": "Бензин",
    "diesel": "Дизель",
    "дизель": "Дизель",
    "gas": "Бензин",
    "gasoline": "Бензин",
    "hybrid": "Гібрид",
    "гібрид": "Гібрид",
    "electric": "Електро",
    "електро": "Електро",
}


def _normalize_label(label: str) -> str:
    return (
        label.lower()
        .replace(",", "")
        .replace(".", "")
        .replace("миль", "")
        .replace("л", "")
        .strip()
    )


def _extract_fuel_from_engine(engine: str | None) -> str | None:
    if not engine:
        return None
    text = engine.lower()
    for key, value in FUEL_KEYWORDS.items():
        if key in text:
            return value
    return None


def parse_cavto_usa(html: str, url: str) -> Car:
    soup = BeautifulSoup(html, "lxml")

    title_el = soup.select_one("h1") or soup.select_one(".product-title")
    title = title_el.get_text(strip=True) if title_el else "Невідома модель"
    car = Car(title=title, url=url)

    car.images = _collect_images(soup)

    data: dict[str, str] = {}

    info = soup.select_one(".product_info")
    if info:
        for span in info.find_all("span"):
            raw_label = span.get_text(" ", strip=True)
            label = _normalize_label(raw_label)
            value_el = span.find("strong")
            if value_el:
                data[label] = value_el.get_text(strip=True)

    data.update(_parse_table_rows(soup.select("table tr")))
    data.update(_parse_definition_list(soup.select("dl")))
    data.update(_parse_list_items(soup.select("ul li")))

    car.mileage = _pick_value(data, {
        "пробіг",
        "пробіг миль",
        "пробег",
        "mileage",
    })

    car.year = _pick_value(data, {
        "рік",
        "год",
        "рік випуску",
        "год выпуска",
        "year",
    })

    car.engine = _pick_value(data, {
        "обсяг",
        "обсяг л",
        "объем",
        "двигун",
        "двигатель",
        "engine",
    })

    car.transmission = _pick_value(data, {
        "тип кпп",
        "кпп",
        "коробка передач",
        "transmission",
    })

    car.drive = _pick_value(data, {
        "привід",
        "привод",
        "drive",
    })

    # 🔥 ГОЛОВНИЙ ФІКС
    car.fuel = (
        _pick_value(data, {"паливо", "топливо", "fuel"})
        or _extract_fuel_from_engine(car.engine)
    )

    for label, value in data.items():
        if label in {
            "пробіг",
            "пробег",
            "mileage",
            "рік",
            "год",
            "рік випуску",
            "год выпуска",
            "year",
            "паливо",
            "топливо",
            "fuel",
            "обсяг",
            "объем",
            "двигун",
            "двигатель",
            "engine",
            "тип кпп",
            "кпп",
            "коробка передач",
            "transmission",
            "привід",
            "привод",
            "drive",
        }:
            continue
        if label in {"стан", "состояние", "condition"}:
            car.extra["condition"] = value
        elif label in {"пошкодження", "ушкодження", "повреждения", "damage"}:
            car.extra["damage"] = value
        else:
            car.extra[label] = value

    car.price_usa = _text(soup, ".price_usa") or _pick_value(
        data, {"ціна сша", "цена сша", "price usa", "usa price"}
    )

    car.price_ua = _text(soup, ".price_ua") or _pick_value(
        data, {"ціна україна", "цена украина", "price ua", "ua price"}
    )

    car.profit = (
        _text(soup, ".car_a strong")
        or _text(soup, ".profit strong")
        or _pick_value(data, {"вигода", "profit", "економія"})
    )

    return car


def _text(soup, selector):
    el = soup.select_one(selector)
    return el.get_text(strip=True) if el else None


def _collect_images(soup: BeautifulSoup) -> list[str]:
    images: list[str] = []
    selectors = [
        "#gallery a[href]",
        ".gallery a[href]",
        ".swiper a[href]",
        ".slick-slide img",
        ".product-gallery img",
        ".car-photos img",
        "img[data-src]",
        "img[src]",
    ]
    for selector in selectors:
        for el in soup.select(selector):
            src = el.get("href") or el.get("data-src") or el.get("src")
            if src and src not in images:
                images.append(src)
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
