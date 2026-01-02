from __future__ import annotations

import re
from datetime import datetime, timezone
from html import unescape

from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message

from app.bot.keyboards.main_menu import main_menu_kb
from app.bot.keyboards.manager import request_phone_kb
from app.bot.states import BotFlow
from app.services.google_sheets import GoogleSheetsService

router = Router()

sheets_service = GoogleSheetsService()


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


@router.message(BotFlow.collect_phone, F.contact)
async def handle_contact(message: Message, state: FSMContext) -> None:
    contact = message.contact
    phone = _normalize_phone(contact.phone_number if contact else "")
    if not phone:
        await message.answer("Будь ласка, надішліть коректний номер телефону.")
        return
    await _save_lead(message, state, phone)


@router.message(BotFlow.collect_phone, F.text == "🏠 Головне меню")
async def back_to_menu(message: Message, state: FSMContext) -> None:
    await state.set_state(BotFlow.main_menu)
    await message.answer("Головне меню 👇", reply_markup=main_menu_kb())


@router.message(BotFlow.collect_phone, F.text)
async def handle_phone_text(message: Message, state: FSMContext) -> None:
    phone = _normalize_phone(message.text or "")
    if not phone:
        await message.answer(
            "Будь ласка, введіть номер телефону у форматі +380XXXXXXXXX або скористайтесь кнопкою."
        )
        return
    await _save_lead(message, state, phone)


async def _start_contact_flow(message: Message, state: FSMContext) -> None:
    await state.set_state(BotFlow.collect_phone)
    await message.answer(
        "Будь ласка, надішліть ваш номер телефону. Менеджер звʼяжеться з вами найближчим часом.",
        reply_markup=request_phone_kb(),
    )


def _normalize_phone(value: str) -> str | None:
    digits = re.sub(r"\\D", "", value)
    if not digits:
        return None
    if len(digits) < 10 or len(digits) > 15:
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


async def _save_lead(message: Message, state: FSMContext, phone: str) -> None:
    data = await state.get_data()
    timestamp = datetime.now(timezone.utc).isoformat()
    user = message.from_user
    username = f"@{user.username}" if user and user.username else ""
    row = [
        timestamp,
        str(user.id if user else ""),
        username,
        phone,
        data.get("region_label", ""),
        data.get("budget_label", ""),
        data.get("preferences", "") or "",
        data.get("car_title", "") or "",
        data.get("car_url", "") or "",
    ]
    stored = await sheets_service.append_lead(row)
    await state.set_state(BotFlow.main_menu)
    if stored:
        await message.answer(
            "Дякуємо! Ваші дані передано менеджеру. Ми звʼяжемося з вами найближчим часом.",
            reply_markup=main_menu_kb(),
        )
    else:
        await message.answer(
            "Дякуємо! Запит отримано. Якщо менеджер не звʼяжеться найближчим часом, "
            "напишіть нам повторно.",
            reply_markup=main_menu_kb(),
        )
