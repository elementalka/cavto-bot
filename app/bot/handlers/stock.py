# app/bot/handlers/stock.py
from __future__ import annotations

from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message

from app.bootstrap import Container
from app.application.search.search_cursor import SearchCursor
from app.bot.handlers._base_flow import (
    cursor_to_state,
    ensure_prefetch,
    fetch_more,
    finalize_lead,
    render_car,
)
from app.bot.keyboards.budget import budget_keyboard
from app.bot.keyboards.main_menu import main_menu_kb
from app.bot.keyboards.manager import request_phone_kb
from app.bot.keyboards.navigation import results_stock_keyboard
from app.bot.keyboards.payment import get_payment_method_keyboard
from app.bot.states import StockSelection
from app.utils.formatters import format_stock_car, parse_budget
from app.utils.phone import normalize_phone

# =========================================================
# CONFIG
# =========================================================

PAGE_SIZE = 10
PREFETCH_AT = 3
FLOW_NAME = "STOCK"


def _infer_currency(budget_raw: str, budget_parsed: dict) -> str | None:
    """
    Повертає 'uah' | 'usd' | None.
    Перший пріоритет — budget_parsed["currency"], якщо parse_budget її дає.
    Далі — best effort по сирому тексту.
    """
    cur = (budget_parsed.get("currency") if isinstance(budget_parsed, dict) else None) or None
    if isinstance(cur, str):
        c = cur.strip().lower()
        if c in {"uah", "грн", "₴"}:
            return "uah"
        if c in {"usd", "$", "usdt"}:
            return "usd"

    s = (budget_raw or "").lower()
    if "$" in s or "usd" in s:
        return "usd"
    if "грн" in s or "₴" in s or "uah" in s:
        return "uah"
    return None


def get_router(container: Container) -> Router:
    router = Router()

    service = container.stock_service
    sheets = container.sheets_service
    cache = container.search_cache
    phone_store = container.user_phone_store

    # =====================================================
    # START
    # =====================================================

    @router.message(F.text.in_({"🚙 Авто в наявності", "🚗 В наявності"}))
    async def start(message: Message, state: FSMContext) -> None:
        # чистимо старий пошук (якщо був)
        old = await state.get_data()
        if old.get("search_id"):
            try:
                await cache.delete(old["search_id"])
            except Exception:
                pass

        await state.clear()
        await state.set_state(StockSelection.waiting_for_budget)
        await message.answer(
            "🚙 <b>Авто в наявності</b>\n\nОберіть бюджет:",
            reply_markup=budget_keyboard(),
            parse_mode="HTML",
        )

    # =====================================================
    # BUDGET
    # =====================================================

    @router.message(StockSelection.waiting_for_budget)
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

        # чистимо старий пошук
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

        await state.set_state(StockSelection.waiting_for_model)
        await message.answer(
            "✍️ Введіть марку авто (наприклад: Toyota)\n"
            "Або «-» для пошуку по всіх марках"
        )

    # =====================================================
    # BRAND → SEARCH
    # =====================================================

    @router.message(StockSelection.waiting_for_model)
    async def model_input(message: Message, state: FSMContext) -> None:
        raw = (message.text or "").strip()

        brand = None
        if raw not in {"-", "—"}:
            brand = raw

        data = await state.get_data()
        budget = data.get("budget_parsed") or {}

        bmin = budget.get("min")
        bmax = budget.get("max")
        currency = _infer_currency(data.get("budget_raw") or "", budget)

        # ВАЖЛИВО:
        # - CavtoStockScraper робить post-filter по model/budget
        # - ми передаємо budget_* у scraper, без дублювання тут
        search_kwargs = {
            "brand": brand,
            "model": None,  # для stock на цьому кроці беремо тільки марку
            "budget_min": bmin,
            "budget_max": bmax,
            "budget_currency": currency,  # 'uah' | 'usd' | None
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
            # повертаємо на вибір бюджету
            await state.clear()
            await state.set_state(StockSelection.waiting_for_budget)
            await message.answer(
                "❌ Нічого не знайдено.\nСпробуйте інший бюджет або марку.",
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

        await state.set_state(StockSelection.browsing_stock)

        await render_car(
            message=message,
            state=state,
            cache=cache,
            formatter=format_stock_car,
            keyboard=results_stock_keyboard,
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
        StockSelection.browsing_stock,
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
                await callback.answer("Авто закінчились", show_alert=True)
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
                formatter=format_stock_car,
                keyboard=results_stock_keyboard,
            )

        await callback.answer()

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
    # CHANGE MODEL
    # =====================================================

    @router.callback_query(StockSelection.browsing_stock, F.data == "change_model")
    async def change_model(callback: CallbackQuery, state: FSMContext) -> None:
        data = await state.get_data()
        if data.get("search_id"):
            try:
                await cache.delete(data["search_id"])
            except Exception:
                pass

        await state.update_data(
            search_id=None,
            cursor=None,
            current_index=0,
            last_message_id=None,
            search_kwargs=None,
        )
        await state.set_state(StockSelection.waiting_for_model)

        if callback.message:
            await callback.message.answer(
                "✍️ Введіть марку авто (наприклад: Toyota)\n"
                "Або «-» для пошуку по всіх марках"
            )
        await callback.answer()
        
    # =====================================================
    # PAYMENT
    # =====================================================

    @router.callback_query(StockSelection.browsing_stock, F.data == "contact_manager")
    async def ask_payment(callback: CallbackQuery, state: FSMContext) -> None:
        await state.set_state(StockSelection.waiting_for_payment_type)
        if callback.message:
            await callback.message.answer(
                "💼 Як плануєте купувати авто?",
                reply_markup=get_payment_method_keyboard(),
            )
        await callback.answer()

    @router.callback_query(StockSelection.waiting_for_payment_type, F.data == "go_back")
    async def payment_back(callback: CallbackQuery, state: FSMContext) -> None:
        await state.set_state(StockSelection.browsing_stock)
        if callback.message:
            await render_car(
                message=callback.message,
                state=state,
                cache=cache,
                formatter=format_stock_car,
                keyboard=results_stock_keyboard,
            )
        await callback.answer("Скасовано")

    @router.callback_query(
        StockSelection.waiting_for_payment_type,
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

        await state.set_state(StockSelection.waiting_for_phone)
        if callback.message:
            await callback.message.answer(
                "📲 Надішліть номер телефону:",
                reply_markup=request_phone_kb(),
            )
        await callback.answer()

    # =====================================================
    # PHONE
    # =====================================================

    @router.message(StockSelection.waiting_for_phone, F.contact)
    async def phone_contact(message: Message, state: FSMContext) -> None:
        phone = normalize_phone(message.contact.phone_number if message.contact else None)
        if not phone:
            await message.answer("❌ Некоректний номер.", reply_markup=request_phone_kb())
            return

        await phone_store.set(message.from_user.id, phone)
        await done(message, state, phone)

    @router.message(StockSelection.waiting_for_phone, F.text)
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
                f"✅ <b>Заявка на {car.title} прийнята!</b>\n"
                "Менеджер звʼяжеться з вами."
            ),
            success_reply_markup=main_menu_kb(),
        )

    return router