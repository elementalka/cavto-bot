from aiogram.types import (
    ReplyKeyboardMarkup,
    KeyboardButton,
    InlineKeyboardMarkup,
    InlineKeyboardButton,
)

# --- CTA під стартовим банером ---
def start_cta_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text="🔥 Розпочати підбір",
                    callback_data="start_selection",
                )
            ]
        ]
    )


# --- ГОЛОВНЕ МЕНЮ ---
def main_menu_kb() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[
            [
                KeyboardButton(text="🚗 Підібрати авто"),
                KeyboardButton(text="🚙 Авто в наявності"),
            ],
            [
                KeyboardButton(text="⭐ Відгуки"),
                KeyboardButton(text="ℹ️ Про нас"),
            ],
            [
                KeyboardButton(text="📞 Викликати менеджера"),
            ],
        ],
        resize_keyboard=True,
        input_field_placeholder="Оберіть розділ меню…",
    )


# --- ВИБІР КРАЇНИ ДЛЯ ПІДБОРУ ---
def car_selection_country_kb() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[
            [
                KeyboardButton(text="🇺🇸 США"),
                KeyboardButton(text="🇰🇷 Корея"),
            ],
            [
                KeyboardButton(text="🇨🇳 Китай"),
            ],
            [
                KeyboardButton(text="⬅️ Назад"),
            ],
        ],
        resize_keyboard=True,
    )

