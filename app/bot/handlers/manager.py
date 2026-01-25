# app/bot/handlers/manager.py
from __future__ import annotations

from datetime import datetime, timezone
from html import unescape

from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message

from app.application.dto.lead import LeadDTO
from app.bootstrap import Container
from app.bot.keyboards.main_menu import main_menu_kb
from app.bot.keyboards.manager import request_phone_kb
from app.bot.states import ManagerFlow
from app.utils.phone import normalize_phone


# =========================================================
# FLOWS
# =========================================================

FLOW_MANAGER = "MANAGER"
FLOW_KOREA = "KOREA_SELECTION"
FLOW_CHINA = "CHINA_SELECTION"


def get_router(container: Container) -> Router:
    router = Router()

    sheets = container.sheets_service
    phone_store = container.user_phone_store

    # =========================================================
    # ENTRY POINTS
    # =========================================================

    @router.message(F.text == "📞 Викликати менеджера")
    async def call_manager(message: Message, state: FSMContext) -> None:
        await start_flow(
            message=message,
            state=state,
            flow=FLOW_MANAGER,
            sheets=sheets,
            phone_store=phone_store,
        )

    @router.message(F.text == "🇰🇷 Корея")
    async def korea(message: Message, state: FSMContext) -> None:
        await start_flow(
            message=message,
            state=state,
            flow=FLOW_KOREA,
            sheets=sheets,
            phone_store=phone_store,
        )

    @router.message(F.text == "🇨🇳 Китай")
    async def china(message: Message, state: FSMContext) -> None:
        await start_flow(
            message=message,
            state=state,
            flow=FLOW_CHINA,
            sheets=sheets,
            phone_store=phone_store,
        )

    @router.callback_query(F.data == "contact_manager")
    async def from_card(callback: CallbackQuery, state: FSMContext) -> None:
        await callback.answer()

        if not callback.message:
            return

        title, url = extract_car(callback.message)
        await state.update_data(
            car_title=title,
            car_url=url,
        )

        await start_flow(
            message=callback.message,
            state=state,
            flow=FLOW_MANAGER,
            sheets=sheets,
            phone_store=phone_store,
        )

    # =========================================================
    # PHONE INPUT (fallback only)
    # =========================================================

    @router.message(ManagerFlow.waiting_for_phone, F.contact)
    async def phone_contact(message: Message, state: FSMContext) -> None:
        phone = normalize_phone(message.contact.phone_number if message.contact else None)
        if not phone:
            await message.answer("❌ Некоректний номер.", reply_markup=request_phone_kb())
            return

        await phone_store.set(message.from_user.id, phone)

        await save_lead(
            message=message,
            state=state,
            phone=phone,
            sheets=sheets,
        )

    @router.message(ManagerFlow.waiting_for_phone, F.text)
    async def phone_text(message: Message, state: FSMContext) -> None:
        if (message.text or "").strip() == "🏠 Головне меню":
            await state.clear()
            await message.answer("Головне меню 👇", reply_markup=main_menu_kb())
            return

        phone = normalize_phone(message.text)
        if not phone:
            await message.answer(
                "📞 Введіть номер у форматі +380XXXXXXXXX",
                reply_markup=request_phone_kb(),
            )
            return

        await phone_store.set(message.from_user.id, phone)

        await save_lead(
            message=message,
            state=state,
            phone=phone,
            sheets=sheets,
        )

    return router


# =========================================================
# FLOW HELPERS
# =========================================================

async def start_flow(
    *,
    message: Message,
    state: FSMContext,
    flow: str,
    sheets,
    phone_store,
) -> None:
    user_id = message.from_user.id

    # фіксуємо flow (Корея / Китай / Менеджер)
    await state.update_data(flow=flow)

    phone = await phone_store.get(user_id)

    # ✅ якщо телефон вже є — одразу зберігаємо lead
    if phone:
        await save_lead(
            message=message,
            state=state,
            phone=phone,
            sheets=sheets,
        )
        return

    # ❗ fallback — просимо номер
    await state.set_state(ManagerFlow.waiting_for_phone)
    await message.answer(
        "📲 Надішліть номер телефону — менеджер звʼяжеться з вами.",
        reply_markup=request_phone_kb(),
    )


async def save_lead(
    *,
    message: Message,
    state: FSMContext,
    phone: str,
    sheets,
) -> None:
    data = await state.get_data()
    user = message.from_user

    lead = LeadDTO(
        created_at=datetime.now(timezone.utc),
        user_id=user.id,
        username=user.username,
        phone=phone,
        flow=data.get("flow", FLOW_MANAGER),
        budget_raw=None,
        payment_type=None,
        car_title=data.get("car_title"),
        car_url=data.get("car_url"),
    )

    try:
        await sheets.append_lead(lead)
    except Exception:
        # не валимо флоу через sheets
        pass

    await state.clear()

    await message.answer(
        "✅ <b>Дякуємо!</b>\nМенеджер звʼяжеться з вами найближчим часом.",
        reply_markup=main_menu_kb(),
        parse_mode="HTML",
    )


# =========================================================
# UTILS
# =========================================================

def extract_car(message: Message) -> tuple[str | None, str | None]:
    text = unescape(message.caption or message.text or "")
    lines = [line.strip() for line in text.splitlines() if line.strip()]

    title: str | None = None
    url: str | None = None

    for line in lines:
        clean = _strip_html(line)
        if clean.startswith(("🚗", "🚘")) and not title:
            title = clean.replace("🚗", "").replace("🚘", "").strip()
        if clean.startswith("🔗") and not url:
            url = clean.replace("🔗", "").strip()

    return title, url


def _strip_html(text: str) -> str:
    import re
    return re.sub(r"<[^>]+>", "", text)