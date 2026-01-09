from app.models.car import Car


def format_usa_car(car: Car) -> str:
    return (
        "🚗 <b>Автомобіль з США</b>\n\n"
        f"🚘 <b>Назва:</b> {car.title}\n"
        f"💰 <b>Ціна в США:</b> {car.price_usa or 'Уточнюйте'}\n"
        f"🇺🇦 <b>Ціна в Україні:</b> {car.price_ua or 'Рахуємо...'}\n"
        f"💵 <b>Вигода:</b> {car.profit or '—'}\n"
        f"🛣 <b>Пробіг:</b> {car.mileage or '—'} миль\n"
        f"📅 <b>Рік:</b> {car.year or '—'}\n"
        f"⛽ <b>Паливо:</b> {car.fuel or '—'}\n"
        f"⚙️ <b>Двигун:</b> {car.engine or '—'}\n"
        f"🔁 <b>Трансмісія:</b> {car.transmission or '—'}\n"
        f"🛞 <b>Привід:</b> {car.drive or '—'}\n"
        f"🛠 <b>Стан:</b> {car.extra.get('condition', '—')}\n"
        f"⚠️ <b>Пошкодження:</b> {car.extra.get('damage', '—')}\n\n"
        f"🔗 <a href='{car.url}'>Детальніше на сайті</a>"
    )


def format_stock_car(car: Car) -> str:
    return (
        "🚘 <b>Авто в наявності</b>\n\n"
        f"🚗 <b>{car.title}</b>\n"
        f"💰 <b>Ціна:</b> {car.price_ua or 'Уточнюйте'}\n"
        f"📅 <b>Рік:</b> {car.year or '—'}\n"
        f"🛣 <b>Пробіг:</b> {car.mileage or '—'} км\n"
        f"⛽ <b>Паливо:</b> {car.fuel or '—'}\n"
        f"⚙️ <b>КПП:</b> {car.transmission or '—'}\n"
        f"🎨 <b>Колір:</b> {car.extra.get('color', '—')}\n"
        f"📍 <b>Місто:</b> {car.extra.get('city', '—')}\n\n"
        f"🔗 <a href='{car.url}'>Детальніше на сайті</a>"
    )

def parse_budget(budget_text: str) -> dict:
    if not budget_text:
        return {"min": None, "max": None, "raw": None}

    raw = budget_text.strip()
    text = raw.lower()

    if text in {"всі", "все", "all"}:
        return {"min": None, "max": None, "raw": raw}

    text = (
        text.replace("тис.", "тис")
        .replace("тис", "000")
        .replace("k", "000")
        .replace("$", "")
        .replace(" ", "")
    )

    try:
        if text.startswith("до"):
            return {"min": None, "max": int(text[2:]), "raw": raw}

        if "–" in text or "-" in text:
            sep = "–" if "–" in text else "-"
            low, high = text.split(sep, 1)
            return {"min": int(low), "max": int(high), "raw": raw}

        if text.endswith("+"):
            return {"min": int(text[:-1]), "max": None, "raw": raw}

        if text.isdigit():
            return {"min": None, "max": int(text), "raw": raw}

    except ValueError:
        pass

    return {"min": None, "max": None, "raw": raw}
