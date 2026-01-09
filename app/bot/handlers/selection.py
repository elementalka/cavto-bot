from __future__ import annotations

from aiogram import Router, F
from aiogram.fsm.context import FSMContext
from aiogram.types import Message

from app.bootstrap import Container
from app.bot.formatters.car import format_car_message
from app.bot.keyboards.inline import contact_manager_kb
from app.bot.keyboards.main_menu import main_menu_kb
from app.bot.keyboards.selection import (
    region_kb,
    budget_kb,
    preferences_kb,
    after_results_kb,
)
from app.bot.states import BotFlow


BUDGET_BUCKETS = {
    "до $10 000": "under_10k",
    "$10 000–$15 000": "10_15k",
    "$15 000–$20 000": "15_20k",
    "$20 000+": "20k_plus",
}

REGION_USA = "usa"
REGION_UA = "ua"


def get_router(container: Container) -> Router:
    router = Router()

    lot_service = container.lot_service
    stock_service = container.stock_service

    @router.message(F.text == "🚗 Підібрати авто")
    async def start_selection(message: Message, state: FSMContext) -> None:
        await state.set_state(BotFlow.select_region)
        await message.answer("Оберіть регіон пошуку:", reply_markup=region_kb())

    @router.message(F.text.in_({"📦 Лоти (США)", "🇺🇸 США"}))
    async def select_region_usa(message: Message, state: FSMContext) -> None:
        await state.update_data(region=REGION_USA, region_label="США")
        await state.set_state(BotFlow.select_budget)
        await message.answer("Оберіть бюджет:", reply_markup=budget_kb())

    @router.message(F.text.in_({"🚗 В наявності", "🇺🇦 Україна"}))
    async def select_region_ua(message: Message, state: FSMContext) -> None:
        await state.update_data(region=REGION_UA, region_label="Україна")
        await state.set_state(BotFlow.select_budget)
        await message.answer("Оберіть бюджет:", reply_markup=budget_kb())

    @router.message(F.text == "🏠 Головне меню")
    async def go_main_menu(message: Message, state: FSMContext) -> None:
        await state.set_state(BotFlow.main_menu)
        await message.answer("Головне меню 👇", reply_markup=main_menu_kb())

    @router.message(F.text.in_(BUDGET_BUCKETS.keys()))
    async def select_budget(message: Message, state: FSMContext) -> None:
        await state.update_data(
            budget=BUDGET_BUCKETS[message.text],
            budget_label=message.text,
        )
        await state.set_state(BotFlow.ask_preferences)
        await message.answer(
            "Напишіть ваші побажання (марка, модель, рік) або натисніть «Пропустити»:",
            reply_markup=preferences_kb(),
        )

    @router.message(BotFlow.ask_preferences)
    async def ask_preferences(message: Message, state: FSMContext) -> None:
        preference_text = message.text if message.text != "Пропустити" else None
        await state.update_data(preferences=preference_text)
        await state.set_state(BotFlow.search)
        await message.answer("⏳ Підбираємо доступні авто...")

        data = await state.get_data()
        region = data.get("region", REGION_USA)
        budget = data.get("budget", "under_10k")

        if region == REGION_UA:
            offers = await stock_service.pick_offers(
                budget_bucket=budget,
                count=3,
            )
        else:
            offers = await lot_service.pick_offers(
                budget_bucket=budget,
                count=3,
            )

        if not offers:
            await state.set_state(BotFlow.no_results)
            await message.answer(
                "На жаль, зараз немає доступних варіантів за вашими параметрами.",
                reply_markup=after_results_kb(),
            )
            return

        await state.set_state(BotFlow.show_results)

        for car in offers:
            caption = format_car_message(car)
            image = car.images[0] if car.images else None

            if image:
                await message.answer_photo(
                    photo=image,
                    caption=caption,
                    reply_markup=contact_manager_kb(),
                    parse_mode="HTML",
                )
            else:
                await message.answer(
                    caption,
                    reply_markup=contact_manager_kb(),
                    parse_mode="HTML",
                )

        await message.answer(
            "Хочете підібрати ще одне авто?",
            reply_markup=after_results_kb(),
        )

    @router.message(F.text == "🔁 Підібрати ще")
    async def restart_flow(message: Message, state: FSMContext) -> None:
        await state.set_state(BotFlow.select_region)
        await message.answer("Оберіть регіон пошуку:", reply_markup=region_kb())

    return router
