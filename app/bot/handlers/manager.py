# app/bot/handlers/manager.py
from __future__ import annotations

import re
from datetime import datetime, timezone
from html import unescape

from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message

from app.bootstrap import Container
from app.bot.keyboards.main_menu import main_menu_kb
from app.bot.keyboards.manager import request_phone_kb
from app.bot.states import ManagerFlow
from app.application.dto.lead import LeadDTO


def get_router(container: Container) -> Router:
    router = Router()
    sheets_service = container.sheets_service

    # ---------- START ----------

    @router.message(F.text.in_({"📞 Викликати менеджера", "📞 Звʼязатися з менеджером"}))
    async def call_manager(message: Message, state: FSMContext) -> None:
        await _start_contact_flow(message, state)

    @router.callback_query(F.data == "contact_manager")
    async def contact_manager(callback: CallbackQuery, state: FSMContext) -> None:
        await callback.answer()
        if callback.message:
            car_title, car_url = _extract_car_context(callback.message)
            if car_title or car_url:
                await state.update_data(car_title=car_title, car_url=car_url)
            await _start_contact_flow(callback.message, state)

    # ---------- PHONE ----------

    @router.message(ManagerFlow.waiting_for_phone, F.contact)
    async def phone_from_contact(message: Message, state: FSMContext) -> None:
        phone = _normalize_phone(message.contact.phone_number if message.contact else "")
        if not phone:
            await message.answer("Будь ласка, надішліть коректний номер телефону.")
            return
        await _save_lead(message, state, phone)

    @router.message(ManagerFlow.waiting_for_phone, F.text == "🏠 Головне меню")
    async def back_to_menu(message: Message, state: FSMContext) -> None:
        await state.clear()
        await message.answer("Головне меню 👇", reply_markup=main_menu_kb())

    @router.message(ManagerFlow.waiting_for_phone, F.text)
    async def phone_from_text(message: Message, state: FSMContext) -> None:
        phone = _normalize_phone(message.text or "")
        if not phone:
            await message.answer(
                "Введіть номер у форматі +380XXXXXXXXX або скористайтесь кнопкою."
            )
            return
        await _save_lead(message, state, phone)

    # ---------- HELPERS ----------

    async def _start_contact_flow(message: Message, state: FSMContext) -> None:
        await state.set_state(ManagerFlow.waiting_for_phone)
        await message.answer(
            "📲 Надішліть ваш номер телефону — менеджер звʼяжеться з вами найближчим часом.",
            reply_markup=request_phone_kb(),
        )

    async def _save_lead(message: Message, state: FSMContext, phone: str) -> None:
        data = await state.get_data()
        user = message.from_user

        lead = LeadDTO(
            created_at=datetime.now(timezone.utc),
            user_id=user.id,
            username=user.username,
            phone=phone,
            flow="MANAGER",
            budget_raw=None,
            payment_type=None,
            car_title=data.get("car_title"),
            car_url=data.get("car_url"),
        )

        await sheets_service.append_lead(lead)
        await state.clear()

        await message.answer(
            "✅ <b>Дякуємо!</b>\nМенеджер звʼяжеться з вами найближчим часом.",
            reply_markup=main_menu_kb(),
            parse_mode="HTML",
        )

    return router


# ---------- UTILS (OUTSIDE get_router) ----------

def _normalize_phone(value: str) -> str | None:
    digits = re.sub(r"\D", "", value)
    if not digits or not (10 <= len(digits) <= 15):
        return None
    return f"+{digits}"


def _extract_car_context(message: Message) -> tuple[str | None, str | None]:
    text = message.caption or message.text or ""
    text = unescape(text)

    lines = [line.strip() for line in text.splitlines() if line.strip()]
    car_title = None
    car_url = None

    if lines:
        title_line = re.sub(r"<[^>]+>", "", lines[0])
        if title_line.startswith("🚗"):
            car_title = title_line.replace("🚗", "", 1).strip()

    for line in lines:
        clean = re.sub(r"<[^>]+>", "", line)
        if clean.startswith("🔗"):
            car_url = clean.replace("🔗", "", 1).strip()
            break

    return car_title, car_url
