from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton

def get_payment_method_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text="💰 Власні кошти", callback_data="payment_own"),
                InlineKeyboardButton(text="🏦 Кредит / Лізинг", callback_data="payment_credit")
            ],
            [
                InlineKeyboardButton(text="🔙 Скасувати", callback_data="go_back")
            ]
        ]
    )