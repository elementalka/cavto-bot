# app/bot/handlers/_base_flow.py
from __future__ import annotations

import logging
from datetime import datetime, timezone
from typing import Any, Callable, Protocol

from aiogram.exceptions import TelegramBadRequest, TelegramNetworkError
from aiogram.fsm.context import FSMContext
from aiogram.types import InputMediaPhoto, Message

from app.application.dto.lead import LeadDTO
from app.application.ports.search_cache import SearchCache
from app.application.search.search_cursor import SearchCursor
from app.models.car import Car
from aiogram.types import ReplyKeyboardRemove

log = logging.getLogger(__name__)


# =========================================================
# SERVICE PROTOCOL (NEW ARCH)
# =========================================================

class SelectorService(Protocol):
    async def pick_offers(
        self,
        *,
        search_kwargs: dict,
        count: int,
        cursor: SearchCursor,
    ) -> tuple[list[Car], SearchCursor]:
        ...


# =========================================================
# CURSOR SERIALIZATION
# =========================================================

def cursor_from_state(data: dict[str, Any]) -> SearchCursor:
    raw = data.get("cursor") or {}
    cursor = SearchCursor(
        page=int(raw.get("page", 1)),
        exhausted=bool(raw.get("exhausted", False)),
    )
    # BaseSelectorService зберігає в cursor.seen_urls рядки "source:raw_key"
    cursor.seen_urls = set(raw.get("seen_urls") or [])
    return cursor


def cursor_to_state(cursor: SearchCursor) -> dict[str, Any]:
    return {
        "page": int(cursor.page),
        "seen_urls": list(cursor.seen_urls),
        "exhausted": bool(cursor.exhausted),
    }


# =========================================================
# INTERNAL HELPERS
# =========================================================

def _car_key(car: Car) -> str | None:
    """
    MUST match BaseSelectorService dedupe logic.

    BaseSelectorService:
      raw_key = external_id or url
      key = f"{car.source}:{raw_key}"
    """
    raw_key = getattr(car, "external_id", None) or getattr(car, "url", None)
    if not raw_key:
        return None

    source = (getattr(car, "source", None) or "unknown").strip()
    return f"{source}:{raw_key}"


def _safe_int(value: Any, default: int = 0) -> int:
    try:
        return int(value)
    except Exception:
        return default


# =========================================================
# PHONE ASK (ONLY UI)
# =========================================================

async def ask_phone(
    *,
    message: Message,
    state: FSMContext,
    next_state: Any,
    keyboard: Any,
) -> None:
    await state.set_state(next_state)
    await message.answer(
        "📲 Надішліть, будь ласка, ваш номер телефону:",
        reply_markup=keyboard,
        parse_mode="HTML",
    )


# =========================================================
# FETCH / PREFETCH
# =========================================================

async def fetch_more(
    *,
    state: FSMContext,
    cache: SearchCache,
    service: SelectorService,
    page_size: int,
) -> bool:
    data = await state.get_data()
    search_id: str | None = data.get("search_id")
    if not search_id:
        return False

    cars = await cache.get(search_id) or []
    cursor = cursor_from_state(data)

    if cursor.exhausted:
        return False

    search_kwargs: dict = data.get("search_kwargs") or {}

    try:
        new_cars, cursor = await service.pick_offers(
            search_kwargs=search_kwargs,
            count=page_size,
            cursor=cursor,
        )
    except Exception:
        log.exception("fetch_more failed")
        return False

    await state.update_data(cursor=cursor_to_state(cursor))

    if not new_cars:
        return False

    # dedupe MUST match BaseSelectorService: "source:raw_key"
    seen_keys: set[str] = set()
    for c in cars:
        k = _car_key(c)
        if k is not None:
            seen_keys.add(k)

    unique: list[Car] = []
    for c in new_cars:
        k = _car_key(c)
        if k is None:
            continue
        if k in seen_keys:
            continue
        seen_keys.add(k)
        unique.append(c)

    if not unique:
        return False

    cars.extend(unique)
    await cache.store_with_id(search_id, cars)
    return True


async def ensure_prefetch(
    *,
    state: FSMContext,
    cache: SearchCache,
    service: SelectorService,
    page_size: int,
    prefetch_at: int,
) -> None:
    data = await state.get_data()
    search_id: str | None = data.get("search_id")
    if not search_id:
        return

    cars = await cache.get(search_id)
    if not cars:
        return

    idx = _safe_int(data.get("current_index", 0), 0)
    remaining = len(cars) - idx - 1

    if remaining <= prefetch_at:
        await fetch_more(
            state=state,
            cache=cache,
            service=service,
            page_size=page_size,
        )


# =========================================================
# RENDER
# =========================================================

async def render_car(
    *,
    message: Message,
    state: FSMContext,
    cache: SearchCache,
    formatter: Callable[[Car], str],
    keyboard: Any,
) -> None:
    data = await state.get_data()
    search_id: str | None = data.get("search_id")
    if not search_id:
        await state.clear()
        return

    cars = await cache.get(search_id)
    if not cars:
        await state.clear()
        return

    idx = _safe_int(data.get("current_index", 0), 0)
    idx = max(0, min(idx, len(cars) - 1))

    # нормалізуємо індекс у state, щоб не було розсинхрону
    await state.update_data(current_index=idx)

    car = cars[idx]
    caption = formatter(car)

    photo: str | None = None
    if getattr(car, "images", None):
        try:
            photo = car.images[0] if car.images else None
        except Exception:
            photo = None

    last_id = data.get("last_message_id")

    async def send_new() -> None:
        if photo:
            sent = await message.answer_photo(
                photo=photo,
                caption=caption,
                reply_markup=keyboard(),
                parse_mode="HTML",
            )
        else:
            sent = await message.answer(
                caption,
                reply_markup=keyboard(),
                parse_mode="HTML",
            )
        await state.update_data(last_message_id=sent.message_id)

    if not last_id:
        await send_new()
        return

    try:
        if photo:
            media = InputMediaPhoto(
                media=photo,
                caption=caption,
                parse_mode="HTML",
            )
            await message.bot.edit_message_media(
                chat_id=message.chat.id,
                message_id=int(last_id),
                media=media,
                reply_markup=keyboard(),
            )
        else:
            await message.bot.edit_message_text(
                chat_id=message.chat.id,
                message_id=int(last_id),
                text=caption,
                reply_markup=keyboard(),
                parse_mode="HTML",
            )
    except (TelegramBadRequest, TelegramNetworkError) as e:
        # типові кейси: message to edit not found / message is not modified / can't edit media etc.
        log.info("render_car edit failed: %s", e)
        await send_new()


# =========================================================
# FINALIZE (LEAD)
# =========================================================

async def finalize_lead(
    *,
    message: Message,
    state: FSMContext,
    cache: SearchCache,
    sheets_service: Any,
    flow: str,
    success_text: Callable[[Car], str],
    success_reply_markup: Any = None,  # 👈 додали
) -> None:
    data = await state.get_data()
    search_id: str | None = data.get("search_id")
    if not search_id:
        await state.clear()
        return

    cars = await cache.get(search_id)
    if not cars:
        await state.clear()
        return

    idx = _safe_int(data.get("current_index", 0), 0)
    idx = max(0, min(idx, len(cars) - 1))
    car = cars[idx]

    lead = LeadDTO(
        created_at=datetime.now(timezone.utc),
        user_id=message.from_user.id,
        username=message.from_user.username,
        phone=data.get("phone"),
        flow=flow,
        budget_raw=data.get("budget_raw"),
        payment_type=data.get("payment_type"),
        car_title=car.title,
        car_url=car.url,
    )

    try:
        await sheets_service.append_lead(lead)
    except Exception:
        log.exception("append_lead failed")

    # прибираємо inline-кнопки з останньої карточки
    last_id = data.get("last_message_id")
    if last_id:
        try:
            await message.bot.edit_message_reply_markup(
                chat_id=message.chat.id,
                message_id=int(last_id),
                reply_markup=None,
            )
        except Exception:
            pass

    try:
        await cache.delete(search_id)
    except Exception:
        pass

    await state.clear()

    await message.answer(
        success_text(car),
        parse_mode="HTML",
        reply_markup=success_reply_markup if success_reply_markup is not None else ReplyKeyboardRemove(),
    )