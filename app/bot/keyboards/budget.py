from aiogram.types import ReplyKeyboardMarkup, KeyboardButton


def budget_keyboard() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="до 10 тис"), KeyboardButton(text="10–15 тис")],
            [KeyboardButton(text="15–20 тис"), KeyboardButton(text="20–25 тис")],
            [KeyboardButton(text="25–30 тис"), KeyboardButton(text="30+ тис")],
            [KeyboardButton(text="Всі")],
            [KeyboardButton(text="⬅️ Назад")],
        ],
        resize_keyboard=True,
        one_time_keyboard=True,
    )
