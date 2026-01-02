from aiogram.types import ReplyKeyboardMarkup, KeyboardButton


def region_kb() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="🇺🇸 США"), KeyboardButton(text="🇺🇦 Україна")],
            [KeyboardButton(text="🏠 Головне меню")],
        ],
        resize_keyboard=True,
        selective=True,
    )


def budget_kb() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="до $10 000"), KeyboardButton(text="$10 000–$15 000")],
            [KeyboardButton(text="$15 000–$20 000"), KeyboardButton(text="$20 000+")],
            [KeyboardButton(text="🏠 Головне меню")],
        ],
        resize_keyboard=True,
        selective=True,
    )


def preferences_kb() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="Пропустити")],
            [KeyboardButton(text="🏠 Головне меню")],
        ],
        resize_keyboard=True,
        selective=True,
    )


def after_results_kb() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="🔁 Підібрати ще"), KeyboardButton(text="🏠 Головне меню")],
        ],
        resize_keyboard=True,
        selective=True,
    )
