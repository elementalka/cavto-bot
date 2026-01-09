# app/bot/handlers/lots.py
from __future__ import annotations

import re
from datetime import datetime, timezone
from typing import Any

from aiogram import Router, F
from aiogram.exceptions import TelegramBadRequest, TelegramNetworkError
from aiogram.fsm.context import FSMContext
from aiogram.types import Message, CallbackQuery, InputMediaPhoto

from app.bootstrap import Container
from app.bot.states import LotSelection
from app.bot.keyboards.budget import budget_keyboard
from app.bot.keyboards.navigation import results_keyboard
from app.bot.keyboards.payment import get_payment_method_keyboard
from app.bot.keyboards.manager import request_phone_kb
from app.utils.formatters import format_usa_car, parse_budget
from app.application.dto.lead import LeadDTO


def get_router(container: Container) -> Router:
    router = Router()

    lot_service = container.lot_service
    sheets_service = container.sheets_service
    cache = container.search_cache

    # -------------------------
    # TUNING (важливо)
    # -------------------------
    PAGE_SIZE = 10           # скільки лотів підвантажувати за раз
    PREFETCH_AT = 3          # коли лишається <= цього — підвантажуємо ще
    MAX_PAGES = 50           # safety, щоб не крутити нескінченно при помилках

    # ---------- helpers ----------

    def _normalize_phone(value: str | None) -> str | None:
        digits = re.sub(r"\D", "", value or "")
        if not digits or not (10 <= len(digits) <= 15):
            return None
        return f"+{digits}"

    async def _ask_phone(message: Message, state: FSMContext) -> None:
        await state.set_state(LotSelection.waiting_for_phone)
        await message.answer(
            "📲 Надішліть, будь ласка, ваш номер телефону:",
            reply_markup=request_phone_kb(),
        )

    async def _fetch_more_lots(state: FSMContext) -> bool:
        """
        Підвантажує ще лотів у cache для поточної сесії.
        Повертає True якщо щось додали, False якщо не змогли/немає.
        """
        data = await state.get_data()
        search_id = data.get("search_id")
        if not search_id:
            return False

        cars = await cache.get(search_id) or []
        budget_raw = data.get("budget_raw", "")
        budget = data.get("budget_parsed") or parse_budget(budget_raw)

        # Підвантаження сторінками (просто лічильник, без offset API)
        page = int(data.get("page", 1))
        if page >= MAX_PAGES:
            return False

        try:
            new_cars = await lot_service.pick_offers(
                budget=budget,
                count=PAGE_SIZE,
            )
        except Exception:
            return False

        if not new_cars:
            return False

        # Дедуплікація по url (або title+url якщо треба)
        seen = {getattr(c, "url", None) for c in cars}
        unique = []
        for c in new_cars:
            u = getattr(c, "url", None)
            if not u:
                continue
            if u in seen:
                continue
            seen.add(u)
            unique.append(c)

        if not unique:
            # нічого нового — збільшуємо page і пробуємо ще раз максимум 1 раз
            await state.update_data(page=page + 1)
            return False

        cars.extend(unique)
        await cache.store_with_id(search_id, cars)  # потрібен метод, див. нижче примітку
        await state.update_data(page=page + 1)
        return True

    async def _ensure_prefetch(state: FSMContext) -> None:
        data = await state.get_data()
        cars = await cache.get(data.get("search_id")) or []
        idx = int(data.get("current_index", 0))

        # якщо до кінця лишилось мало — підвантажуємо
        if len(cars) - 1 - idx <= PREFETCH_AT:
            await _fetch_more_lots(state)

    async def _end_of_list_message(callback: CallbackQuery, state: FSMContext) -> None:
        """
        Замість "Більше авто немає" — пропонуємо дії:
        🔁 Підібрати ще / 🔍 Змінити модель / 🏠 Головне меню
        (Кнопки мають бути реалізовані в results_keyboard() або окремій клавіатурі)
        """
        # пробуємо підвантажити ще
        added = await _fetch_more_lots(state)
        if added:
            await callback.answer()
            await show_current_car(callback.message, state)
            return

        # якщо не додалось — показуємо "меню кінця"
        await callback.answer("Лоти закінчилися для поточного підбору.", show_alert=True)

        # Важливо: results_keyboard() має містити ці callback_data:
        # - "refetch" (🔁 Підібрати ще)
        # - "change_model" (🔍 Змінити модель) або можна прибрати, якщо модель не використовується в USA flow
        # - "go_menu" (🏠 Головне меню)
        # Якщо ще не додав — тимчасово просто залишимо існуючу клавіатуру.
        try:
            await callback.message.answer(
                "⚠️ Для поточного підбору авто більше немає.\n\n"
                "Оберіть дію:\n"
                "🔁 Підібрати ще\n"
                "🔍 Змінити модель\n"
                "🏠 Головне меню",
                reply_markup=results_keyboard(),
            )
        except Exception:
            pass

    # ---------- START FLOW ----------

    @router.message(F.text == "🚗 Авто з США")
    async def start_usa_flow(message: Message, state: FSMContext):
        await state.clear()
        await state.set_state(LotSelection.waiting_for_budget)
        await message.answer(
            "🇺🇸 <b>Пошук авто з США</b>\n\nОберіть бюджет:",
            reply_markup=budget_keyboard(),
            parse_mode="HTML",
        )

    # ---------- BUDGET ----------

    @router.message(LotSelection.waiting_for_budget)
    async def handle_budget(message: Message, state: FSMContext):
        budget_raw = (message.text or "").strip()
        budget = parse_budget(budget_raw)

        status = await message.answer("🔍 Шукаю варіанти...")

        try:
            cars = await lot_service.pick_offers(
                budget=budget,
                count=PAGE_SIZE,
            )
        finally:
            try:
                await status.delete()
            except Exception:
                pass

        if not cars:
            await message.answer("❌ Нічого не знайдено.")
            return

        # Дедуп на старті
        uniq = []
        seen = set()
        for c in cars:
            u = getattr(c, "url", None)
            if not u or u in seen:
                continue
            seen.add(u)
            uniq.append(c)

        search_id = await cache.store(uniq)

        await state.update_data(
            search_id=search_id,
            current_index=0,
            last_message_id=None,
            budget_raw=budget_raw,
            budget_parsed=budget,
            page=1,
        )
        await state.set_state(LotSelection.browsing_lots)

        await show_current_car(message, state)

    # ---------- NAVIGATION ----------

    @router.callback_query(LotSelection.browsing_lots, F.data.in_({"show_next", "show_prev"}))
    async def navigate(callback: CallbackQuery, state: FSMContext):
        data = await state.get_data()
        cars = await cache.get(data.get("search_id")) or []

        if not cars:
            await callback.answer("Сесія пошуку завершена. Почніть знову.", show_alert=True)
            await state.clear()
            return

        delta = 1 if callback.data == "show_next" else -1
        index = int(data.get("current_index", 0)) + delta

        if index < 0:
            await callback.answer("Це перше авто", show_alert=True)
            return

        # якщо виходимо за поточний список — пробуємо підвантажити
        if index >= len(cars):
            await _end_of_list_message(callback, state)
            return

        await state.update_data(current_index=index)
        await _ensure_prefetch(state)

        await show_current_car(callback.message, state)
        await callback.answer()

    # ---------- EXTRA ACTIONS (для кнопок кінця списку) ----------

    @router.callback_query(LotSelection.browsing_lots, F.data == "refetch")
    async def refetch(callback: CallbackQuery, state: FSMContext):
        status = await callback.message.answer("🔄 Підбираю ще варіанти...")
        try:
            added = await _fetch_more_lots(state)
        finally:
            try:
                await status.delete()
            except Exception:
                pass

        if not added:
            await callback.answer("Не вдалося знайти нові авто. Спробуйте змінити бюджет.", show_alert=True)
            return

        # показуємо перше нове (поточний index не чіпаємо; просто лишаємось на ньому)
        await show_current_car(callback.message, state)
        await callback.answer()

    @router.callback_query(LotSelection.browsing_lots, F.data == "go_menu")
    async def go_menu(callback: CallbackQuery, state: FSMContext):
        # тут лише чистимо пошук
        data = await state.get_data()
        sid = data.get("search_id")
        if sid:
            try:
                await cache.delete(sid)
            except Exception:
                pass
        await state.clear()
        await callback.answer("Ок", show_alert=False)
        await callback.message.answer("🏠 Повертаємось у головне меню.")

    # ---------- PAYMENT ----------

    @router.callback_query(LotSelection.browsing_lots, F.data == "contact_manager")
    async def ask_payment(callback: CallbackQuery, state: FSMContext):
        await state.set_state(LotSelection.waiting_for_payment_type)
        await callback.message.answer(
            "💼 Як плануєте придбати авто?",
            reply_markup=get_payment_method_keyboard(),
        )
        await callback.answer()

    @router.callback_query(LotSelection.waiting_for_payment_type, F.data.startswith("payment_"))
    async def accept_payment(callback: CallbackQuery, state: FSMContext):
        payment = "Власні кошти" if callback.data == "payment_own" else "Кредит/Лізинг"
        await state.update_data(payment_type=payment)
        await _ask_phone(callback.message, state)
        await callback.answer()

    # ---------- PHONE ----------

    @router.message(LotSelection.waiting_for_phone, F.contact)
    async def phone_from_contact(message: Message, state: FSMContext):
        phone = _normalize_phone(message.contact.phone_number if message.contact else None)
        if not phone:
            await message.answer("Будь ласка, надішліть коректний номер телефону.")
            return
        await state.update_data(phone=phone)
        await finalize(message, state)

    @router.message(LotSelection.waiting_for_phone, F.text)
    async def phone_from_text(message: Message, state: FSMContext):
        phone = _normalize_phone(message.text)
        if not phone:
            await message.answer("Введіть номер у форматі +380XXXXXXXXX або надішліть контактом.")
            return
        await state.update_data(phone=phone)
        await finalize(message, state)

    async def finalize(message: Message, state: FSMContext):
        data = await state.get_data()
        cars = await cache.get(data.get("search_id")) or []

        if not cars:
            await message.answer("Сесія завершена. Почніть пошук знову.")
            await state.clear()
            return

        car = cars[int(data.get("current_index", 0))]
        user = message.from_user

        lead = LeadDTO(
            created_at=datetime.now(timezone.utc),
            user_id=user.id,
            username=user.username,
            phone=data.get("phone"),
            flow="USA_LOTS",
            budget_raw=data.get("budget_raw"),
            payment_type=data.get("payment_type"),
            car_title=car.title,
            car_url=car.url,
        )

        await sheets_service.append_lead(lead)

        sid = data.get("search_id")
        if sid:
            try:
                await cache.delete(sid)
            except Exception:
                pass
        await state.clear()

        await message.answer(
            "✅ <b>Заявку прийнято!</b>\n\n"
            f"🚘 {car.title}\n"
            "📞 Менеджер зателефонує вам найближчим часом.",
            parse_mode="HTML",
        )

    # ---------- RENDER (edit in place, без таймаутів) ----------

    async def show_current_car(message: Message, state: FSMContext):
        data = await state.get_data()
        cars = await cache.get(data.get("search_id")) or []

        if not cars:
            await message.answer("Сесія завершена. Почніть пошук знову.")
            await state.clear()
            return

        car = cars[int(data.get("current_index", 0))]
        caption = format_usa_car(car)
        photo = car.images[0] if getattr(car, "images", None) else None
        last_message_id = data.get("last_message_id")

        # Telegram інколи валиться на edit_message_media якщо "message is not modified"
        async def _send_new() -> None:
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

        if not last_message_id:
            await _send_new()
            return

        try:
            if photo:
                media = InputMediaPhoto(media=photo, caption=caption, parse_mode="HTML")
                await message.bot.edit_message_media(
                    chat_id=message.chat.id,
                    message_id=last_message_id,
                    media=media,
                    reply_markup=results_keyboard(),
                )
            else:
                await message.bot.edit_message_text(
                    chat_id=message.chat.id,
                    message_id=last_message_id,
                    text=caption,
                    reply_markup=results_keyboard(),
                    parse_mode="HTML",
                )
        except TelegramBadRequest:
            # повідомлення могло бути видалене/не можна редагувати — шлемо нове
            await _send_new()
        except TelegramNetworkError:
            # щоб не падало весь апдейт — просто відправляємо нове
            await _send_new()

    return router
