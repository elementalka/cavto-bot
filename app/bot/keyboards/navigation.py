from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton


def manager_keyboard():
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
                    text="⬅️ Назад",
                    callback_data="go_back"
                )
            ]
        ]
    )
    def results_keyboard():
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text="➡️ Показати ще",
                    callback_data="show_next"
                )
            ],
            [
                InlineKeyboardButton(
                    text="📞 Звʼязатися з менеджером",
                    callback_data="contact_manager"
                )
            ],
            [
                InlineKeyboardButton(
                    text="⬅️ Назад",
                    callback_data="go_back"
                )
            ]
        ]
    )
    def share_contact_keyboard():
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
def model_choice_keyboard():
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text="✅ Так", callback_data="stock_model_yes"),
                InlineKeyboardButton(text="❌ Ні", callback_data="stock_model_no"),
            ]
        ]
    )