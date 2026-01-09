from aiogram.types import (
    InlineKeyboardMarkup,
    InlineKeyboardButton,
    ReplyKeyboardMarkup,
    KeyboardButton,
)


# ===== КНОПКА ВИКЛИКУ МЕНЕДЖЕРА =====

def manager_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text="📞 Звʼязатися з менеджером",
                    callback_data="contact_manager",
                )
            ],
            [
                InlineKeyboardButton(
                    text="🏠 Головне меню",
                    callback_data="go_menu",
                )
            ],
        ]
    )


# ===== НАВІГАЦІЯ ПО РЕЗУЛЬТАТАХ =====

def results_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            # Навігація
            [
                InlineKeyboardButton(text="⬅️", callback_data="show_prev"),
                InlineKeyboardButton(text="➡️", callback_data="show_next"),
            ],
            # Основна дія
            [
                InlineKeyboardButton(
                    text="📞 Це авто мені цікаве",
                    callback_data="contact_manager",
                )
            ],
            # Додаткові дії
            [
                InlineKeyboardButton(
                    text="🔁 Підібрати ще",
                    callback_data="refetch",
                ),
                InlineKeyboardButton(
                    text="🔍 Змінити модель",
                    callback_data="change_model",
                ),
            ],
            # Вихід
            [
                InlineKeyboardButton(
                    text="🏠 Головне меню",
                    callback_data="go_menu",
                )
            ],
        ]
    )


# ===== КНОПКА ПОДІЛИТИСЬ КОНТАКТОМ (START GATE) =====

def share_contact_keyboard() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[
            [
                KeyboardButton(
                    text="📲 Поділитись номером",
                    request_contact=True,
                )
            ]
        ],
        resize_keyboard=True,
        one_time_keyboard=True,
    )


# ===== ВИБІР МОДЕЛІ (STOCK) =====

def model_choice_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text="✅ Так",
                    callback_data="stock_model_yes",
                ),
                InlineKeyboardButton(
                    text="❌ Ні",
                    callback_data="stock_model_no",
                ),
            ]
        ]
    )
