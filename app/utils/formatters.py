def format_usa_car(car: dict) -> str:
    return (
        "🚗 Автомобіль з США\n\n"
        f"🚘 Назва: {car.get('title')}\n"
        f"💰 Ціна в США: ${car.get('price_usa')}\n"
        f"🇺🇦 Ціна в Україні: ${car.get('price_ua')}\n"
        f"💵 Вигода: ${car.get('benefit')}\n"
        f"🛣 Пробіг: {car.get('mileage')} миль\n"
        f"📅 Рік: {car.get('year')}\n"
        f"⛽ Паливо: {car.get('fuel')}\n"
        f"⚙️ Двигун: {car.get('engine')} л\n"
        f"🔁 Трансмісія: {car.get('transmission')}\n"
        f"🛞 Привід: {car.get('drive')}\n"
        f"🛠 Стан: {car.get('condition')}\n"
        f"⚠️ Пошкодження: {car.get('damage')}\n\n"
        f"🔗 Деталі: {car.get('details_url')}"
    )


def format_stock_car(car: dict) -> str:
    return (
        "🚘 Авто в наявності\n\n"
        f"🚗 {car.get('title')}\n"
        f"💰 Ціна: ${car.get('price')}\n"
        f"📅 Рік: {car.get('year')}\n"
        f"🛣 Пробіг: {car.get('mileage')} км\n"
        f"⛽ Паливо: {car.get('fuel')}\n"
        f"⚙️ КПП: {car.get('transmission')}\n"
        f"🎨 Колір: {car.get('color')}\n"
        f"📍 Місто: {car.get('city')}\n\n"
        f"🔗 Деталі: {car.get('details_url')}"
    )

def parse_budget(budget_text: str) -> dict:
    """
    Повертає {'min': int|None, 'max': int|None, 'raw': str}
    """
    if not budget_text:
        return {"min": None, "max": None, "raw": None}

    raw = budget_text
    text = budget_text.replace("$", "").replace(" ", "")

    if text.startswith("До"):
        max_v = int(text.replace("До", ""))
        return {"min": None, "max": max_v, "raw": raw}

    if "–" in text:
        low, high = text.split("–")
        return {"min": int(low), "max": int(high), "raw": raw}

    if text.endswith("+"):
        min_v = int(text.replace("+", ""))
        return {"min": min_v, "max": None, "raw": raw}

    return {"min": None, "max": None, "raw": raw}