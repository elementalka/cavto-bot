# app/bot/keyboards/navigation.py

from aiogram.types import (
    InlineKeyboardMarkup,
    InlineKeyboardButton,
    ReplyKeyboardMarkup,
    KeyboardButton,
)

# =========================================================
# MANAGER
# =========================================================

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


# =========================================================
# RESULTS — STOCK (UA)
# =========================================================

def results_stock_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text="⬅️",
                    callback_data="show_prev",
                ),
                InlineKeyboardButton(
                    text="➡️",
                    callback_data="show_next",
                ),
            ],
            [
                InlineKeyboardButton(
                    text="📞 Це авто мені цікаве",
                    callback_data="contact_manager",
                )
            ],
            [
                InlineKeyboardButton(
                    text="🔍 Змінити модель",
                    callback_data="change_model",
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


# =========================================================
# RESULTS — USA LOTS
# =========================================================

def results_lots_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text="⬅️",
                    callback_data="show_prev",
                ),
                InlineKeyboardButton(
                    text="➡️",
                    callback_data="show_next",
                ),
            ],
            [
                InlineKeyboardButton(
                    text="📞 Це авто мені цікаве",
                    callback_data="contact_manager",
                )
            ],
            [
                InlineKeyboardButton(
                    text="🔁 Підібрати ще",
                    callback_data="refetch",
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


# =========================================================
# START — CONTACT GATE
# =========================================================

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


# =========================================================
# STOCK — MODEL CHOICE
# =========================================================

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
