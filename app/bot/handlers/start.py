# app/bot/handlers/start.py
from __future__ import annotations

import re

from aiogram import Router, F
from aiogram.fsm.context import FSMContext
from aiogram.types import Message, CallbackQuery

from app.bot.keyboards.main_menu import main_menu_kb, start_cta_kb
from app.bot.keyboards.navigation import share_contact_keyboard
from app.bot.states import StartFlow
from app.config import settings


def get_router() -> Router:
    router = Router()

    # ---------- /START ----------

    @router.message(F.text == "/start")
    async def start_cmd(message: Message, state: FSMContext) -> None:
        await state.clear()
        await state.set_state(StartFlow.waiting_for_contact)

        caption = (
            "<b>Вітаємо в C AVTO 👋</b>\n\n"
            "Ми допомагаємо підібрати та придбати авто:\n"
            "🇺🇸 з США під замовлення\n"
            "🇺🇦 авто в наявності в Україні\n\n"
            "📲 Щоб продовжити, поділіться своїм номером телефону.\n"
            "Це потрібно, щоб менеджер міг швидко звʼязатись з вами."
        )

        try:
            await message.answer_photo(
                photo=str(settings.start_banner_url),
                caption=caption,
                reply_markup=share_contact_keyboard(),
                parse_mode="HTML",
            )
        except Exception:
            await message.answer(
                caption,
                reply_markup=share_contact_keyboard(),
                parse_mode="HTML",
            )

    # ---------- CONTACT REQUIRED ----------

    @router.message(StartFlow.waiting_for_contact, F.contact)
    async def contact_received(message: Message, state: FSMContext) -> None:
        phone = _normalize_phone(message.contact.phone_number if message.contact else "")
        if not phone:
            await message.answer(
                "❌ Не вдалося розпізнати номер.\nБудь ласка, скористайтесь кнопкою нижче.",
                reply_markup=share_contact_keyboard(),
            )
            return

        await state.update_data(phone=phone)
        await state.clear()

        await message.answer(
            "✅ <b>Дякуємо!</b>\n\n"
            "Тепер ви можете скористатись усіма можливостями бота 👇",
            reply_markup=main_menu_kb(),
            parse_mode="HTML",
        )

    @router.message(StartFlow.waiting_for_contact)
    async def contact_required_guard(message: Message) -> None:
        await message.answer(
            "⚠️ Бот не може продовжувати без вашого номера телефону.\n\n"
            "Це потрібно для наших менеджерів, щоб швидко звʼязатися з вами у разі потреби.",
            reply_markup=share_contact_keyboard(),
        )

    # ---------- CTA BUTTON ----------

    @router.callback_query(F.data == "start_selection")
    async def start_selection(callback: CallbackQuery, state: FSMContext) -> None:
        data = await state.get_data()
        if not data.get("phone"):
            await callback.answer()
            await callback.message.answer(
                "⚠️ Спочатку поділіться своїм номером телефону.",
                reply_markup=share_contact_keyboard(),
            )
            return

        await callback.answer()
        await callback.message.answer(
            "Оберіть потрібний розділ 👇",
            reply_markup=main_menu_kb(),
        )
        await callback.message.edit_reply_markup(reply_markup=None)

    # ---------- INFO ----------

    @router.message(F.text.in_({"ℹ️ Про нас", "Про нас"}))
    async def about(message: Message, state: FSMContext) -> None:
        data = await state.get_data()
        if not data.get("phone"):
            await message.answer(
                "📲 Щоб переглянути інформацію, поділіться контактом.",
                reply_markup=share_contact_keyboard(),
            )
            return

        text = (
            "<b>C AVTO</b> — ваш надійний партнер у світі авто.\n\n"
            "🇺🇸 США — викуп та доставка «під ключ»\n"
            "🇺🇦 Україна — перевірені авто в наявності\n\n"
            "📞 Наші менеджери завжди на звʼязку"
        )
        await message.answer(text, parse_mode="HTML")

    @router.message(F.text.in_({"⭐ Відгуки", "Відгуки"}))
    async def reviews(message: Message, state: FSMContext) -> None:
        data = await state.get_data()
        if not data.get("phone"):
            await message.answer(
                "📲 Щоб переглянути відгуки, поділіться контактом.",
                reply_markup=share_contact_keyboard(),
            )
            return

        await message.answer(
            "💬 Відгуки наших клієнтів:\n"
            "https://instagram.com/c_avto_ua"
        )

    return router


# ---------- UTILS ----------

def _normalize_phone(value: str) -> str | None:
    digits = re.sub(r"\D", "", value or "")
    if not digits or not (10 <= len(digits) <= 15):
        return None
    return f"+{digits}"
