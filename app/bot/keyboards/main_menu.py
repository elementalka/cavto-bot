from aiogram.types import ReplyKeyboardMarkup, KeyboardButton, InlineKeyboardMarkup, InlineKeyboardButton

# --- 1. Інлайн-кнопка для старту (під картинкою) ---
def start_cta_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text="🔥 Розпочати підбір", callback_data="start_selection")
            ]
        ]
    )

# --- 2. Головне меню (кнопки внизу) ---
def main_menu_kb() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[
            [
                KeyboardButton(text="🚗 Авто з США"),
                KeyboardButton(text="🚙 Авто в наявності")
            ],
            [
                KeyboardButton(text="⭐ Відгуки"),
                KeyboardButton(text="ℹ️ Про нас")
            ],
            [
                KeyboardButton(text="📞 Викликати менеджера")
            ]
        ],
        resize_keyboard=True,
        input_field_placeholder="Оберіть розділ меню..."
    )