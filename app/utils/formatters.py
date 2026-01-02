from app.models.car import Car

def format_usa_car(car: Car) -> str:
    """Форматує об'єкт Car (USA)"""
    return (
        "🚗 <b>Автомобіль з США</b>\n\n"
        f"🚘 <b>Назва:</b> {car.title}\n"
        f"💰 <b>Ціна в США:</b> ${car.price_usa or 'Уточнюйте'}\n"
        f"🇺🇦 <b>Ціна в Україні:</b> ${car.price_ua or 'Рахуємо...'}\n"
        f"💵 <b>Вигода:</b> ${car.profit or '0'}\n"
        f"🛣 <b>Пробіг:</b> {car.mileage or 'Не вказано'} миль\n"
        f"📅 <b>Рік:</b> {car.year or 'Не вказано'}\n"
        f"⛽ <b>Паливо:</b> {car.fuel or 'Не вказано'}\n"
        f"⚙️ <b>Двигун:</b> {car.engine or '-'}\n"
        f"🔁 <b>Трансмісія:</b> {car.transmission or '-'}\n"
        f"🛞 <b>Привід:</b> {car.drive or '-'}\n"
        # Ці поля ми беремо з extra, бо їх немає в основній моделі dataclass
        f"🛠 <b>Стан:</b> {car.extra.get('condition', 'Не вказано')}\n"
        f"⚠️ <b>Пошкодження:</b> {car.extra.get('damage', 'Не вказано')}\n\n"
        f"🔗 <a href='{car.url}'>Детальніше на сайті</a>"
    )


def format_stock_car(car: Car) -> str:
    """Форматує об'єкт Car (Stock)"""
    return (
        "🚘 <b>Авто в наявності</b>\n\n"
        f"🚗 <b>{car.title}</b>\n"
        f"💰 <b>Ціна:</b> ${car.price_usa or 'Уточнюйте'}\n" # Використовуємо price_usa як основну ціну
        f"📅 <b>Рік:</b> {car.year or '-'}\n"
        f"🛣 <b>Пробіг:</b> {car.mileage or '-'} км\n"
        f"⛽ <b>Паливо:</b> {car.fuel or '-'}\n"
        f"⚙️ <b>КПП:</b> {car.transmission or '-'}\n"
        # Ці поля також беремо з extra
        f"🎨 <b>Колір:</b> {car.extra.get('color', 'Не вказано')}\n"
        f"📍 <b>Місто:</b> {car.extra.get('city', 'Чернівці')}\n\n"
        f"🔗 <a href='{car.url}'>Детальніше на сайті</a>"
    )


def parse_budget(budget_text: str) -> dict:
    """
    Повертає {'min': int|None, 'max': int|None, 'raw': str}
    """
    if not budget_text:
        return {"min": None, "max": None, "raw": None}

    raw = budget_text
    # Чистимо від зайвих символів
    text = budget_text.replace("$", "").replace(" ", "").strip()

    try:
        if text.startswith("До"):
            max_v = int(text.replace("До", ""))
            return {"min": None, "max": max_v, "raw": raw}

        if "–" in text:
            parts = text.split("–")
            if len(parts) == 2:
                low, high = parts
                return {"min": int(low), "max": int(high), "raw": raw}
        
        # Якщо користувач ввів просто "10000" (без "До")
        if text.isdigit():
             return {"min": None, "max": int(text), "raw": raw}

        if text.endswith("+"):
            min_v = int(text.replace("+", ""))
            return {"min": min_v, "max": None, "raw": raw}
            
    except ValueError:
        # Якщо щось пішло не так при перетворенні в число
        pass

    return {"min": None, "max": None, "raw": raw}