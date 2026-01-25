# app/bot/handlers/lots.py
from __future__ import annotations

from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message

from app.bootstrap import Container
from app.application.search.search_cursor import SearchCursor
from app.bot.handlers._base_flow import (
    cursor_from_state,
    cursor_to_state,
    ensure_prefetch,
    fetch_more,
    finalize_lead,
    render_car,
)
from app.bot.keyboards.budget import budget_keyboard
from app.bot.keyboards.main_menu import main_menu_kb
from app.bot.keyboards.manager import request_phone_kb
from app.bot.keyboards.navigation import results_lots_keyboard
from app.bot.keyboards.payment import get_payment_method_keyboard
from app.bot.states import LotSelection
from app.utils.formatters import format_usa_car, parse_budget
from app.utils.phone import normalize_phone

# =========================================================
# CONFIG
# =========================================================

PAGE_SIZE = 10
PREFETCH_AT = 3
FLOW_NAME = "USA_LOTS"


def _parse_brand_model(raw: str | None) -> tuple[str | None, str | None]:
    """
    Ввід:
      - "Toyota Camry" -> ("Toyota", "Camry")
      - "Toyota"       -> ("Toyota", None)
      - "-" / "—"      -> (None, None)  # пошук без бренду/моделі
    """
    if not raw:
        return None, None
    s = raw.strip()
    if not s or s in {"-", "—"}:
        return None, None

    parts = [p for p in s.split() if p]
    if not parts:
        return None, None

    brand = parts[0]
    model = " ".join(parts[1:]) if len(parts) > 1 else None
    return brand, model


def get_router(container: Container) -> Router:
    router = Router()

    service = container.lot_service
    sheets = container.sheets_service
    cache = container.search_cache
    phone_store = container.user_phone_store

    # =====================================================
    # START
    # =====================================================

    @router.message(F.text.in_({"🚗 Авто з США", "🇺🇸 США"}))
    async def start(message: Message, state: FSMContext) -> None:
        old = await state.get_data()
        if old.get("search_id"):
            try:
                await cache.delete(old["search_id"])
            except Exception:
                pass

        await state.clear()
        await state.set_state(LotSelection.waiting_for_budget)
        await message.answer(
            "🇺🇸 <b>Підбір авто з США</b>\n\nОберіть бюджет:",
            reply_markup=budget_keyboard(),
            parse_mode="HTML",
        )

    # =====================================================
    # BUDGET
    # =====================================================

    @router.message(LotSelection.waiting_for_budget)
    async def budget_chosen(message: Message, state: FSMContext) -> None:
        text = (message.text or "").strip()

        if text == "⬅️ Назад":
            old = await state.get_data()
            if old.get("search_id"):
                try:
                    await cache.delete(old["search_id"])
                except Exception:
                    pass

            await state.clear()
            await message.answer("Головне меню 👇", reply_markup=main_menu_kb())
            return

        budget = parse_budget(text)

        old = await state.get_data()
        if old.get("search_id"):
            try:
                await cache.delete(old["search_id"])
            except Exception:
                pass

        await state.update_data(
            budget_raw=text,
            budget_parsed=budget,
            search_kwargs=None,
            cursor=None,
            search_id=None,
            current_index=0,
            last_message_id=None,
            payment_type=None,
        )

        await state.set_state(LotSelection.waiting_for_model)
        await message.answer(
            "✍️ Введіть марку та модель авто (наприклад: Toyota Camry)\n"
            "Або надішліть «-» для пошуку без бренду/моделі"
        )

    # =====================================================
    # MODEL → SEARCH
    # =====================================================

    @router.message(LotSelection.waiting_for_model)
    async def model_input(message: Message, state: FSMContext) -> None:
        raw = (message.text or "").strip()
        brand, model = _parse_brand_model(raw)

        data = await state.get_data()
        budget = data.get("budget_parsed") or {}
        usa_min = int(budget.get("min") or 0)
        usa_max = int(budget.get("max") or 999_999)

        # ✅ дозволяємо бренд=None (пошук тільки по бюджету)
        search_kwargs = {
            "brand": brand,  # може бути None
            "model": model,  # може бути None
            "usa_price_min": usa_min,
            "usa_price_max": usa_max,
        }

        cursor = SearchCursor()

        status = await message.answer("🔍 Шукаю авто...")
        try:
            cars, cursor = await service.pick_offers(
                search_kwargs=search_kwargs,
                count=PAGE_SIZE,
                cursor=cursor,
            )
        finally:
            try:
                await status.delete()
            except Exception:
                pass

        if not cars:
            await state.clear()
            await state.set_state(LotSelection.waiting_for_budget)
            await message.answer(
                "❌ Нічого не знайдено.\nСпробуйте інший бюджет або модель/марку.",
                reply_markup=budget_keyboard(),
            )
            return

        search_id = await cache.store(cars)

        await state.update_data(
            search_kwargs=search_kwargs,
            cursor=cursor_to_state(cursor),
            search_id=search_id,
            current_index=0,
            last_message_id=None,
        )
        await state.set_state(LotSelection.browsing_lots)

        await render_car(
            message=message,
            state=state,
            cache=cache,
            formatter=format_usa_car,
            keyboard=results_lots_keyboard,
        )

        await ensure_prefetch(
            state=state,
            cache=cache,
            service=service,
            page_size=PAGE_SIZE,
            prefetch_at=PREFETCH_AT,
        )

    # =====================================================
    # NAVIGATION
    # =====================================================

    @router.callback_query(
        LotSelection.browsing_lots,
        F.data.in_({"show_next", "show_prev"}),
    )
    async def navigate(callback: CallbackQuery, state: FSMContext) -> None:
        data = await state.get_data()
        cars = await cache.get(data.get("search_id")) or []

        delta = 1 if callback.data == "show_next" else -1
        index = int(data.get("current_index", 0)) + delta

        if index < 0:
            await callback.answer("Це перше авто", show_alert=True)
            return

        if index >= len(cars):
            added = await fetch_more(
                state=state,
                cache=cache,
                service=service,
                page_size=PAGE_SIZE,
            )
            if not added:
                await callback.answer(
                    "Лоти закінчилися для поточного підбору.",
                    show_alert=True,
                )
                return

        await state.update_data(current_index=index)

        await ensure_prefetch(
            state=state,
            cache=cache,
            service=service,
            page_size=PAGE_SIZE,
            prefetch_at=PREFETCH_AT,
        )

        if callback.message:
            await render_car(
                message=callback.message,
                state=state,
                cache=cache,
                formatter=format_usa_car,
                keyboard=results_lots_keyboard,
            )

        await callback.answer()

    # =====================================================
    # REFETCH (🔁 Підібрати ще)
    # =====================================================

    @router.callback_query(LotSelection.browsing_lots, F.data == "refetch")
    async def refetch(callback: CallbackQuery, state: FSMContext) -> None:
        data = await state.get_data()

        # видаляємо старий кеш, але курсор НЕ скидаємо на page=1
        if data.get("search_id"):
            try:
                await cache.delete(data["search_id"])
            except Exception:
                pass

        search_kwargs = data.get("search_kwargs") or {}

        # беремо курсор зі state (він уже має page=2 після першого підбору)
        cursor = cursor_from_state(data)
        if cursor.exhausted:
            cursor = SearchCursor()  # якщо вже все — тоді “новий старт”

        status = await callback.message.answer("🔍 Оновлюю підбір...") if callback.message else None
        try:
            cars, cursor = await service.pick_offers(
                search_kwargs=search_kwargs,
                count=PAGE_SIZE,
                cursor=cursor,
            )
        finally:
            if status:
                try:
                    await status.delete()
                except Exception:
                    pass

        if not cars:
            await state.set_state(LotSelection.browsing_lots)
            await callback.answer("Немає нових лотів для цього підбору.", show_alert=True)
            return

        search_id = await cache.store(cars)

        await state.update_data(
            cursor=cursor_to_state(cursor),
            search_id=search_id,
            current_index=0,
            last_message_id=None,
        )

        if callback.message:
            await render_car(
                message=callback.message,
                state=state,
                cache=cache,
                formatter=format_usa_car,
                keyboard=results_lots_keyboard,
            )
            await ensure_prefetch(
                state=state,
                cache=cache,
                service=service,
                page_size=PAGE_SIZE,
                prefetch_at=PREFETCH_AT,
            )

        await callback.answer("Оновлено")

    # =====================================================
    # GO MENU
    # =====================================================

    @router.callback_query(F.data == "go_menu")
    async def go_menu(callback: CallbackQuery, state: FSMContext) -> None:
        data = await state.get_data()
        if data.get("search_id"):
            try:
                await cache.delete(data["search_id"])
            except Exception:
                pass

        await state.clear()
        if callback.message:
            await callback.message.answer("Головне меню 👇", reply_markup=main_menu_kb())
        await callback.answer()

    # =====================================================
    # PAYMENT
    # =====================================================

    @router.callback_query(LotSelection.browsing_lots, F.data == "contact_manager")
    async def ask_payment(callback: CallbackQuery, state: FSMContext) -> None:
        await state.set_state(LotSelection.waiting_for_payment_type)
        if callback.message:
            await callback.message.answer(
                "💼 Як плануєте придбати авто?",
                reply_markup=get_payment_method_keyboard(),
            )
        await callback.answer()

    @router.callback_query(LotSelection.waiting_for_payment_type, F.data == "go_back")
    async def payment_back(callback: CallbackQuery, state: FSMContext) -> None:
        await state.set_state(LotSelection.browsing_lots)
        if callback.message:
            await render_car(
                message=callback.message,
                state=state,
                cache=cache,
                formatter=format_usa_car,
                keyboard=results_lots_keyboard,
            )
        await callback.answer("Скасовано")

    @router.callback_query(
        LotSelection.waiting_for_payment_type,
        F.data.in_({"payment_own", "payment_credit"}),
    )
    async def payment_accept(callback: CallbackQuery, state: FSMContext) -> None:
        payment = "Власні кошти" if callback.data == "payment_own" else "Кредит/Лізинг"
        await state.update_data(payment_type=payment)

        phone = await phone_store.get(callback.from_user.id)
        if phone:
            if callback.message:
                await done(callback.message, state, phone)
            await callback.answer()
            return

        await state.set_state(LotSelection.waiting_for_phone)
        if callback.message:
            await callback.message.answer(
                "📲 Надішліть номер телефону:",
                reply_markup=request_phone_kb(),
            )
        await callback.answer()

    # =====================================================
    # PHONE
    # =====================================================

    @router.message(LotSelection.waiting_for_phone, F.contact)
    async def phone_contact(message: Message, state: FSMContext) -> None:
        phone = normalize_phone(message.contact.phone_number if message.contact else None)
        if not phone:
            await message.answer("❌ Некоректний номер.", reply_markup=request_phone_kb())
            return

        await phone_store.set(message.from_user.id, phone)
        await done(message, state, phone)

    @router.message(LotSelection.waiting_for_phone, F.text)
    async def phone_text(message: Message, state: FSMContext) -> None:
        phone = normalize_phone(message.text)
        if not phone:
            await message.answer(
                "📞 Введіть номер у форматі +380XXXXXXXXX",
                reply_markup=request_phone_kb(),
            )
            return

        await phone_store.set(message.from_user.id, phone)
        await done(message, state, phone)

    # =====================================================
    # FINALIZE
    # =====================================================

    async def done(message: Message, state: FSMContext, phone: str) -> None:
        await state.update_data(phone=phone)

        await finalize_lead(
            message=message,
            state=state,
            cache=cache,
            sheets_service=sheets,
            flow=FLOW_NAME,
            success_text=lambda car: (
                "✅ <b>Заявку прийнято!</b>\n\n"
                f"🚘 {car.title}\n"
                "📞 Менеджер зателефонує вам найближчим часом."
            ),
            success_reply_markup=main_menu_kb(),
        )

    return router