from aiogram.types import ReplyKeyboardMarkup, KeyboardButton


def main_menu_kb() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="🚗 Підібрати авто")],
            [KeyboardButton(text="📦 Лоти (США)"), KeyboardButton(text="🚗 В наявності")],
            [KeyboardButton(text="⭐ Відгуки"), KeyboardButton(text="ℹ️ Про нас")],
            [KeyboardButton(text="📞 Звʼязатися з менеджером")],
        ],
        resize_keyboard=True,
        selective=True,
    )
