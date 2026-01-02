from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton, ReplyKeyboardMarkup, KeyboardButton

def manager_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text="📞 Звʼязатися з менеджером",
                    callback_data="contact_manager"
                )
            ],
            [
                InlineKeyboardButton(
                    text="🔙 Назад",
                    callback_data="go_back"
                )
            ]
        ]
    )

def results_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            # Рядок навігації: Вліво / Вправо
            [
                InlineKeyboardButton(text="⬅️", callback_data="show_prev"),
                InlineKeyboardButton(text="➡️", callback_data="show_next")
            ],
            # Головна кнопка
            [
                InlineKeyboardButton(
                    text="⚡️ ЦЕ АВТО МЕНІ ЦІКАВЕ",
                    callback_data="contact_manager"
                )
            ],
            # Вихід
            [
                InlineKeyboardButton(
                    text="🔙 Повернутись в меню",
                    callback_data="go_back"
                )
            ]
        ]
    )

def share_contact_keyboard() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[
            [
                KeyboardButton(
                    text="📲 Поділитись номером",
                    request_contact=True
                )
            ]
        ],
        resize_keyboard=True,
        one_time_keyboard=True
    )

def model_choice_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text="✅ Так", callback_data="stock_model_yes"),
                InlineKeyboardButton(text="❌ Ні", callback_data="stock_model_no"),
            ]
        ]
    )