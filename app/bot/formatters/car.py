from app.models.car import Car


def format_car_message(car: Car) -> str:
    parts = [f"🚗 <b>{car.title}</b>"]

    if car.year:
        parts.append(f"📅 Рік: {car.year}")
    if car.mileage:
        parts.append(f"🧭 Пробіг: {car.mileage}")
    if car.fuel:
        parts.append(f"⛽ Паливо: {car.fuel}")
    if car.engine:
        parts.append(f"⚙️ Двигун: {car.engine}")
    if car.transmission:
        parts.append(f"🕹 КПП: {car.transmission}")
    if car.drive:
        parts.append(f"🚙 Привід: {car.drive}")

    if car.price_usa:
        parts.append(f"💵 Ціна США: {car.price_usa}")
    if car.price_ua:
        parts.append(f"💰 Ціна в Україні: {car.price_ua}")
    if car.profit:
        parts.append(f"📈 Вигода: {car.profit}")

    if car.extra:
        for key, value in car.extra.items():
            parts.append(f"• {key.title()}: {value}")

    parts.append(f"🔗 {car.url}")
    return "\n".join(parts)
