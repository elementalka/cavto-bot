# utils/formatters.py
from __future__ import annotations

import re
from typing import Any

from app.models.car import Car


def _v(value: Any) -> str | None:
    """
    Нормалізує значення:
    - None / "" / "—" -> None
    - інакше повертає str
    """
    if value is None:
        return None
    v = str(value).strip()
    if not v or v == "—":
        return None
    return v


def _get_extra(car: Car) -> dict:
    extra = getattr(car, "extra", None)
    return extra if isinstance(extra, dict) else {}


def _get_money(*vals: Any) -> int | None:
    """
    Бере перше валідне int з кількох можливих атрибутів.
    """
    for v in vals:
        if v is None:
            continue
        try:
            if isinstance(v, str):
                digits = re.sub(r"[^\d]", "", v)
                if not digits:
                    continue
                return int(digits)
            return int(v)
        except Exception:
            continue
    return None


def _fmt_money(value: int | None, suffix: str = "$") -> str | None:
    if value is None:
        return None
    s = f"{int(value):,}".replace(",", " ")
    return f"{s} {suffix}"


def _get_int(*vals: Any) -> int | None:
    for v in vals:
        if v is None:
            continue
        try:
            return int(v)
        except Exception:
            continue
    return None


# =========================================================
# FORMATTERS
# =========================================================

def format_usa_car(car: Car) -> str:
    """
    Під LOTS (CavtoLotsScraper) у Car зараз поля:
      - price_usd, price_market_usd, profit_usd, mileage_km, year, fuel, engine, transmission, drive, url
    Але залишаємо фолбеки під старі назви (price_usa/price_ua/profit/mileage).
    """
    lines: list[str] = []

    lines.append("🚗 <b>Автомобіль з США</b>")
    lines.append("")
    lines.append(f"🚘 <b>{_v(getattr(car, 'title', None)) or 'Unknown'}</b>")

    price_usa = _get_money(
        getattr(car, "price_usd", None),
        getattr(car, "price_usa", None),
        getattr(car, "price", None),
    )
    if price_usa is not None:
        lines.append(f"💰 <b>Ціна в США:</b> {_fmt_money(price_usa) or _v(price_usa)}")

    price_ua = _get_money(
        getattr(car, "price_market_usd", None),
        getattr(car, "price_ua", None),
        getattr(car, "price_uah", None),
    )
    if price_ua is not None:
        # якщо це market_usd — показуємо як "$"
        lines.append(f"🇺🇦 <b>Ціна в Україні:</b> {_fmt_money(price_ua) or _v(price_ua)}")

    profit = _get_money(
        getattr(car, "profit_usd", None),
        getattr(car, "profit", None),
    )
    if profit is not None:
        lines.append(f"💵 <b>Вигода:</b> {_fmt_money(profit) or _v(profit)}")

    mileage_km = _get_int(
        getattr(car, "mileage_km", None),
        getattr(car, "mileage", None),
    )
    if mileage_km is not None:
        lines.append(f"🛣 <b>Пробіг:</b> {mileage_km:,}".replace(",", " ") + " км")

    year = _get_int(getattr(car, "year", None))
    if year is not None:
        lines.append(f"📅 <b>Рік:</b> {year}")

    fuel = _v(getattr(car, "fuel", None))
    if fuel:
        lines.append(f"⛽ <b>Паливо:</b> {fuel}")

    engine = _v(getattr(car, "engine", None))
    if engine:
        lines.append(f"⚙️ <b>Двигун:</b> {engine}")

    transmission = _v(getattr(car, "transmission", None))
    if transmission:
        lines.append(f"🔁 <b>Трансмісія:</b> {transmission}")

    drive = _v(getattr(car, "drive", None))
    if drive:
        lines.append(f"🛞 <b>Привід:</b> {drive}")

    extra = _get_extra(car)
    condition = _v(extra.get("condition"))
    damage = _v(extra.get("damage"))

    if condition:
        lines.append(f"🛠 <b>Стан:</b> {condition}")
    if damage:
        lines.append(f"⚠️ <b>Пошкодження:</b> {damage}")

    url = _v(getattr(car, "url", None))
    if url:
        lines.append("")
        lines.append(f"🔗 <a href='{url}'>Детальніше на сайті</a>")

    return "\n".join(lines)


def format_stock_car(car: Car) -> str:
    lines: list[str] = []

    lines.append("🚘 <b>Авто в наявності</b>")
    lines.append("")
    lines.append(f"🚗 <b>{_v(getattr(car, 'title', None)) or 'Unknown'}</b>")

    uah = getattr(car, "price_uah", None)
    usd = getattr(car, "price_usd", None)

    if uah is not None and usd is not None:
        lines.append(
            f"💰 <b>Ціна:</b> {_fmt_money(int(uah), suffix='₴')} / {_fmt_money(int(usd), suffix='$')}"
        )
    elif uah is not None:
        lines.append(f"💰 <b>Ціна:</b> {_fmt_money(int(uah), suffix='₴')}")
    elif usd is not None:
        lines.append(f"💰 <b>Ціна:</b> {_fmt_money(int(usd), suffix='$')}")

    year = _get_int(getattr(car, "year", None))
    if year is not None:
        lines.append(f"📅 <b>Рік:</b> {year}")

    mileage_km = _get_int(getattr(car, "mileage_km", None), getattr(car, "mileage", None))
    if mileage_km is not None:
        lines.append(f"🛣 <b>Пробіг:</b> {mileage_km:,}".replace(",", " ") + " км")

    fuel = _v(getattr(car, "fuel", None))
    if fuel:
        lines.append(f"⛽ <b>Паливо:</b> {fuel}")

    transmission = _v(getattr(car, "transmission", None))
    if transmission:
        lines.append(f"⚙️ <b>КПП:</b> {transmission}")

    extra = _get_extra(car)
    color = _v(extra.get("color"))
    city = _v(extra.get("city"))

    if color:
        lines.append(f"🎨 <b>Колір:</b> {color}")
    if city:
        lines.append(f"📍 <b>Місто:</b> {city}")

    url = _v(getattr(car, "url", None))
    if url:
        lines.append("")
        lines.append(f"🔗 <a href='{url}'>Детальніше на сайті</a>")

    return "\n".join(lines)


# =========================================================
# BUDGET PARSER (ROBUST)
# =========================================================

_NUM_RE = re.compile(r"\d+")


def parse_budget(text: str) -> dict:
    """
    Парсить бюджет з кнопок / тексту.
    Підтримує:
    - 'до 10 тис' / 'до $10k'
    - '10–15 тис' / '10-15'
    - '30+ тис'
    - 'Всі'
    Повертає: {"min": int|None, "max": int|None}
    """
    if not text:
        return {"min": None, "max": None}

    text_l = text.lower().strip()

    if text_l in {"всі", "усі", "all"}:
        return {"min": None, "max": None}

    # нормалізація розділювачів
    norm = (
        text_l.replace("–", "-")
        .replace("—", "-")
        .replace("$", "")
        .replace("₴", "")
        .replace("€", "")
        .replace(",", " ")
    )

    is_thousands = ("тис" in norm) or ("тыс" in norm) or ("k" in norm)

    nums = [int(n) for n in _NUM_RE.findall(norm)]
    if not nums:
        return {"min": None, "max": None}

    # якщо "тис"/"k" — множимо невеликі значення
    if is_thousands:
        fixed: list[int] = []
        for n in nums:
            fixed.append(n * 1000 if n < 1000 else n)
        nums = fixed

    # логіка інтерпретації
    if "+" in norm:
        return {"min": nums[0], "max": None}

    if "до" in norm:
        return {"min": None, "max": nums[0]}

    if "-" in norm and len(nums) >= 2:
        return {"min": nums[0], "max": nums[1]}

    # 1 число без явних маркерів
    return {"min": nums[0], "max": None}