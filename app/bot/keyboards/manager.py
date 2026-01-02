from aiogram.types import ReplyKeyboardMarkup, KeyboardButton


def request_phone_kb() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="📱 Надіслати номер", request_contact=True)],
            [KeyboardButton(text="🏠 Головне меню")],
        ],
        resize_keyboard=True,
        selective=True,
    )
