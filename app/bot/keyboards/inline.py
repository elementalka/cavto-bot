from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton


def contact_manager_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text="📞 Звʼязатися з менеджером", callback_data="contact_manager"
                )
            ]
        ]
    )


def start_cta_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="🚗 Підібрати авто", callback_data="start_selection")]
        ]
    )
