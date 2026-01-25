# app/bot/handlers/start.py
from __future__ import annotations

from aiogram import Router, F
from aiogram.fsm.context import FSMContext
from aiogram.types import Message, CallbackQuery

from app.bootstrap import Container
from app.bot.keyboards.main_menu import (
    main_menu_kb,
    car_selection_country_kb,
)
from app.bot.keyboards.navigation import share_contact_keyboard
from app.config import settings
from app.utils.phone import normalize_phone


def get_router(container: Container) -> Router:
    router = Router()
    phone_store = container.user_phone_store

    # =====================================================
    # /START
    # =====================================================

    @router.message(F.text == "/start")
    async def start_cmd(message: Message, state: FSMContext) -> None:
        # FSM очищаємо, телефон НЕ чіпаємо (він у Redis)
        await state.clear()

        caption = (
            "<b>Вітаємо в C AVTO 👋</b>\n\n"
            "Ми допомагаємо підібрати та придбати авто:\n"
            "🇺🇸 з США під замовлення\n"
            "🇺🇦 авто в наявності в Україні\n"
            "🇰🇷 авто з Кореї\n\n"
            "📲 Щоб продовжити — поділіться номером телефону."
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

    # =====================================================
    # CONTACT GATE (ЄДИНЕ місце збору телефону)
    # =====================================================

    @router.message(F.contact)
    async def contact_received(message: Message, state: FSMContext) -> None:
        phone = normalize_phone(
            message.contact.phone_number if message.contact else None
        )

        if not phone:
            await message.answer(
                "❌ Не вдалося розпізнати номер.\n"
                "Скористайтесь кнопкою нижче.",
                reply_markup=share_contact_keyboard(),
            )
            return

        # 🔑 зберігаємо телефон у Redis
        await phone_store.set(message.from_user.id, phone)

        # FSM чистимо — телефон тут більше НЕ живе
        await state.clear()

        await message.answer(
            "✅ <b>Дякуємо!</b>\n\n"
            "Оберіть потрібний розділ 👇",
            reply_markup=main_menu_kb(),
            parse_mode="HTML",
        )

    # =====================================================
    # CTA (INLINE)
    # =====================================================

    @router.callback_query(F.data == "start_selection")
    async def start_selection(callback: CallbackQuery, state: FSMContext) -> None:
        await callback.answer()

        phone = await phone_store.get(callback.from_user.id)
        if not phone:
            await callback.message.answer(
                "📲 Спочатку поділіться номером телефону.",
                reply_markup=share_contact_keyboard(),
            )
            return

        await callback.message.answer(
            "Оберіть потрібний розділ 👇",
            reply_markup=main_menu_kb(),
        )

        try:
            await callback.message.edit_reply_markup(reply_markup=None)
        except Exception:
            pass

    # =====================================================
    # MAIN MENU — PICK CAR
    # =====================================================

    @router.message(F.text == "🚗 Підібрати авто")
    async def pick_car(message: Message, state: FSMContext) -> None:
        phone = await phone_store.get(message.from_user.id)

        if not phone:
            await message.answer(
                "📲 Для підбору авто поділіться номером телефону.",
                reply_markup=share_contact_keyboard(),
            )
            return

        await state.clear()

        await message.answer(
            "Оберіть країну для підбору авто 👇",
            reply_markup=car_selection_country_kb(),
        )

    # =====================================================
    # INFO
    # =====================================================

    @router.message(F.text.in_({"ℹ️ Про нас", "Про нас"}))
    async def about(message: Message, state: FSMContext) -> None:
        phone = await phone_store.get(message.from_user.id)
        if not phone:
            await message.answer(
                "📲 Для доступу поділіться номером телефону.",
                reply_markup=share_contact_keyboard(),
            )
            return

        await message.answer(
            "<b>C AVTO</b>\n\n"
            "🇺🇸 США — авто під замовлення\n"
            "🇺🇦 Україна — авто в наявності\n"
            "🇰🇷 Корея — індивідуальний підбір\n"
            "🇨🇳 Китай — індивідуальний підбір\n\n"
            "📞 Менеджер допоможе з будь-яким питанням",
            parse_mode="HTML",
        )



    @router.message(F.text.in_({"⭐ Відгуки", "Відгуки"}))
    async def reviews(message: Message, state: FSMContext) -> None:
        phone = await phone_store.get(message.from_user.id)
        if not phone:
            await message.answer(
                "📲 Для перегляду відгуків поділіться номером.",
                reply_markup=share_contact_keyboard(),
            )
            return

        await message.answer(
            "💬 Відгуки наших клієнтів:\n"
            "https://instagram.com/c_avto_ua"
        )

    return router
