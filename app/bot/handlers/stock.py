# app/bot/handlers/stock.py
from __future__ import annotations

import re
from datetime import datetime, timezone

from aiogram import Router, F
from aiogram.exceptions import TelegramBadRequest, TelegramNetworkError
from aiogram.fsm.context import FSMContext
from aiogram.types import Message, CallbackQuery, InputMediaPhoto

from app.bootstrap import Container
from app.bot.states import StockSelection
from app.bot.keyboards.budget import budget_keyboard
from app.bot.keyboards.navigation import results_keyboard, model_choice_keyboard
from app.bot.keyboards.payment import get_payment_method_keyboard
from app.bot.keyboards.manager import request_phone_kb
from app.utils.formatters import format_stock_car, parse_budget
from app.application.dto.lead import LeadDTO


def get_router(container: Container) -> Router:
    router = Router()

    stock_service = container.stock_service
    sheets_service = container.sheets_service
    cache = container.search_cache

    # ---------- TUNING ----------
    PAGE_SIZE = 10
    PREFETCH_AT = 3
    MAX_PAGES = 50

    # ---------- helpers ----------

    def _normalize_phone(value: str | None) -> str | None:
        digits = re.sub(r"\D", "", value or "")
        if not digits or not (10 <= len(digits) <= 15):
            return None
        return f"+{digits}"

    async def _ask_phone(message: Message, state: FSMContext) -> None:
        await state.set_state(StockSelection.waiting_for_phone)
        await message.answer(
            "📲 Надішліть, будь ласка, ваш номер телефону:",
            reply_markup=request_phone_kb(),
        )

    async def _fetch_more(state: FSMContext) -> bool:
        data = await state.get_data()
        search_id = data.get("search_id")
        if not search_id:
            return False

        cars = await cache.get(search_id) or []
        budget = data.get("budget_parsed", {})
        model = data.get("model")
        page = int(data.get("page", 1))

        if page >= MAX_PAGES:
            return False

        try:
            new_cars = await stock_service.pick_offers(
                budget=budget,
                model=model,
                count=PAGE_SIZE,
            )
        except Exception:
            return False

        if not new_cars:
            return False

        seen = {c.url for c in cars if c.url}
        unique = [c for c in new_cars if c.url and c.url not in seen]

        if not unique:
            await state.update_data(page=page + 1)
            return False

        cars.extend(unique)
        await cache.store_with_id(search_id, cars)
        await state.update_data(page=page + 1)
        return True

    async def _ensure_prefetch(state: FSMContext) -> None:
        data = await state.get_data()
        cars = await cache.get(data.get("search_id")) or []
        idx = int(data.get("current_index", 0))

        if len(cars) - 1 - idx <= PREFETCH_AT:
            await _fetch_more(state)

    # ---------- START FLOW ----------

    @router.message(F.text.in_({"🚙 Авто в наявності", "🚗 В наявності"}))
    async def start_stock_flow(message: Message, state: FSMContext):
        await state.clear()
        await state.set_state(StockSelection.waiting_for_budget)
        await message.answer(
            "🚙 <b>Авто в наявності</b>\n\nОберіть бюджет:",
            reply_markup=budget_keyboard(),
            parse_mode="HTML",
        )

    # ---------- BUDGET ----------

    @router.message(StockSelection.waiting_for_budget)
    async def choose_budget(message: Message, state: FSMContext):
        budget_raw = message.text or ""
        budget = parse_budget(budget_raw)

        await state.update_data(
            budget_raw=budget_raw,
            budget_parsed=budget,
        )

        await message.answer(
            "Чи шукаєте ви конкретну модель?",
            reply_markup=model_choice_keyboard(),
        )

    # ---------- MODEL ----------

    @router.callback_query(F.data == "stock_model_yes")
    async def ask_model(callback: CallbackQuery, state: FSMContext):
        await state.set_state(StockSelection.browsing_stock)
        await callback.message.answer("✍️ Введіть марку та модель (наприклад: BMW X5):")
        await callback.answer()

    @router.callback_query(F.data == "stock_model_no")
    async def no_model(callback: CallbackQuery, state: FSMContext):
        await state.update_data(model=None)
        await state.set_state(StockSelection.browsing_stock)
        await perform_search(callback.message, state)
        await callback.answer()

    @router.message(StockSelection.browsing_stock, F.text)
    async def set_model_and_search(message: Message, state: FSMContext):
        await state.update_data(model=message.text)
        await perform_search(message, state)

    # ---------- SEARCH ----------

    async def perform_search(message: Message, state: FSMContext):
        data = await state.get_data()
        budget = data.get("budget_parsed", {})
        model = data.get("model")

        status = await message.answer("🔍 Шукаю авто...")

        try:
            cars = await stock_service.pick_offers(
                budget=budget,
                model=model,
                count=PAGE_SIZE,
            )
        finally:
            try:
                await status.delete()
            except Exception:
                pass

        if not cars:
            await message.answer("❌ На жаль, нічого не знайдено.")
            return

        uniq, seen = [], set()
        for c in cars:
            if c.url and c.url not in seen:
                seen.add(c.url)
                uniq.append(c)

        search_id = await cache.store(uniq)

        await state.update_data(
            search_id=search_id,
            current_index=0,
            last_message_id=None,
            page=1,
        )

        await show_current_car(message, state)

    # ---------- NAVIGATION ----------

    @router.callback_query(
        StockSelection.browsing_stock,
        F.data.in_({"show_next", "show_prev"}),
    )
    async def navigate(callback: CallbackQuery, state: FSMContext):
        data = await state.get_data()
        cars = await cache.get(data.get("search_id")) or []

        if not cars:
            await callback.answer("Сесія завершена.", show_alert=True)
            await state.clear()
            return

        delta = 1 if callback.data == "show_next" else -1
        index = int(data.get("current_index", 0)) + delta

        if index < 0:
            await callback.answer("Це перше авто", show_alert=True)
            return

        if index >= len(cars):
            added = await _fetch_more(state)
            if not added:
                await callback.answer("Авто для цього підбору закінчились", show_alert=True)
                return
            cars = await cache.get(data.get("search_id")) or []
            if index >= len(cars):
                return

        await state.update_data(current_index=index)
        await _ensure_prefetch(state)
        await show_current_car(callback.message, state)
        await callback.answer()

    # ---------- PAYMENT ----------

    @router.callback_query(StockSelection.browsing_stock, F.data == "contact_manager")
    async def ask_payment(callback: CallbackQuery, state: FSMContext):
        await state.set_state(StockSelection.waiting_for_payment_type)
        await callback.message.answer(
            "💼 Як плануєте купувати авто?",
            reply_markup=get_payment_method_keyboard(),
        )
        await callback.answer()

    @router.callback_query(StockSelection.waiting_for_payment_type, F.data.startswith("payment_"))
    async def accept_payment(callback: CallbackQuery, state: FSMContext):
        payment = "Власні кошти" if callback.data == "payment_own" else "Кредит/Лізинг"
        await state.update_data(payment_type=payment)
        await _ask_phone(callback.message, state)
        await callback.answer()

    # ---------- PHONE ----------

    @router.message(StockSelection.waiting_for_phone, F.contact)
    async def phone_from_contact(message: Message, state: FSMContext):
        phone = _normalize_phone(message.contact.phone_number if message.contact else None)
        if not phone:
            await message.answer("Некоректний номер.")
            return
        await state.update_data(phone=phone)
        await finalize(message, state)

    @router.message(StockSelection.waiting_for_phone, F.text)
    async def phone_from_text(message: Message, state: FSMContext):
        phone = _normalize_phone(message.text)
        if not phone:
            await message.answer("Формат: +380XXXXXXXXX")
            return
        await state.update_data(phone=phone)
        await finalize(message, state)

    async def finalize(message: Message, state: FSMContext):
        data = await state.get_data()
        cars = await cache.get(data.get("search_id")) or []

        if not cars:
            await state.clear()
            return

        car = cars[int(data.get("current_index", 0))]
        user = message.from_user

        lead = LeadDTO(
            created_at=datetime.now(timezone.utc),
            user_id=user.id,
            username=user.username,
            phone=data.get("phone"),
            flow="STOCK",
            budget_raw=data.get("budget_raw"),
            payment_type=data.get("payment_type"),
            car_title=car.title,
            car_url=car.url,
        )

        await sheets_service.append_lead(lead)
        await cache.delete(data.get("search_id"))
        await state.clear()

        await message.answer(
            f"✅ <b>Заявка на {car.title} прийнята!</b>\n"
            "Менеджер зв'яжеться з вами.",
            parse_mode="HTML",
        )

    # ---------- RENDER ----------

    async def show_current_car(message: Message, state: FSMContext):
        data = await state.get_data()
        cars = await cache.get(data.get("search_id")) or []

        if not cars:
            await state.clear()
            return

        car = cars[int(data.get("current_index", 0))]
        caption = format_stock_car(car)
        photo = car.images[0] if car.images else None
        last_id = data.get("last_message_id")

        async def send_new():
            if photo:
                sent = await message.answer_photo(
                    photo=photo,
                    caption=caption,
                    reply_markup=results_keyboard(),
                    parse_mode="HTML",
                )
            else:
                sent = await message.answer(
                    caption,
                    reply_markup=results_keyboard(),
                    parse_mode="HTML",
                )
            await state.update_data(last_message_id=sent.message_id)

        if not last_id:
            await send_new()
            return

        try:
            if photo:
                media = InputMediaPhoto(media=photo, caption=caption, parse_mode="HTML")
                await message.bot.edit_message_media(
                    chat_id=message.chat.id,
                    message_id=last_id,
                    media=media,
                    reply_markup=results_keyboard(),
                )
            else:
                await message.bot.edit_message_text(
                    chat_id=message.chat.id,
                    message_id=last_id,
                    text=caption,
                    reply_markup=results_keyboard(),
                    parse_mode="HTML",
                )
        except (TelegramBadRequest, TelegramNetworkError):
            await send_new()

    return router
