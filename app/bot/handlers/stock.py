from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from aiogram.fsm.context import FSMContext

from app.bot.states import StockFlow
from app.bot.keyboards.budget import stock_budget_keyboard
from app.bot.keyboards.navigation import (
    model_choice_keyboard,
    results_keyboard,
    share_contact_keyboard,
)
from app.infrastructure.scrapers.cavto_stock import CavtoStockScraper
from app.utils.formatters import format_stock_car, parse_budget
from app.infrastructure.reporting.sheets import GoogleSheetsReporter

router = Router()


@router.message(F.text == "🚘 Авто в наявності")
async def start_stock_flow(message: Message, state: FSMContext):
    await state.clear()
    await state.set_state(StockFlow.choose_budget)

    await message.answer(
        "Оберіть ваш бюджет:",
        reply_markup=stock_budget_keyboard()
    )


@router.message(StockFlow.choose_budget)
async def stock_choose_budget(message: Message, state: FSMContext):
    if message.text == "⬅️ Назад":
        await state.clear()
        await message.answer("Повертаємось у головне меню.")
        return

    await state.update_data(budget=message.text)
    await state.set_state(StockFlow.has_model)

    await message.answer(
        "Чи маєте конкретну модель авто?",
        reply_markup=model_choice_keyboard()
    )


@router.callback_query(F.callback_data == "stock_model_yes")
async def stock_has_model_yes(callback: CallbackQuery, state: FSMContext):
    await state.set_state(StockFlow.enter_model)
    await callback.message.answer(
        "Введіть марку та модель авто (наприклад: Audi A3):"
    )
    await callback.answer()


@router.callback_query(F.callback_data == "stock_model_no")
async def stock_has_model_no(callback: CallbackQuery, state: FSMContext):
    await state.update_data(model=None)
    await load_stock_results(callback.message, state)
    await callback.answer()


@router.message(StockFlow.enter_model)
async def stock_enter_model(message: Message, state: FSMContext):
    await state.update_data(model=message.text)
    await load_stock_results(message, state)


async def load_stock_results(message: Message, state: FSMContext):
    data = await state.get_data()

    scraper = CavtoStockScraper()
    cars = scraper.search(
        budget=data.get("budget"),
        model=data.get("model"),
        limit=5
    )

    if not cars:
        await message.answer("❌ За вашим запитом нічого не знайдено.")
        return

    await state.update_data(cars=cars, index=0)
    await state.set_state(StockFlow.viewing_results)

    await show_next_car(message, state)


async def show_next_car(message: Message, state: FSMContext):
    data = await state.get_data()
    cars = data.get("cars", [])
    index = data.get("index", 0)

    if index >= len(cars):
        await message.answer("Це всі доступні варіанти.")
        return

    car = cars[index]
    caption = format_stock_car(car)

    await state.update_data(index=index + 1)

    if car.get("image"):
        await message.answer_photo(
            photo=car["image"],
            caption=caption,
            reply_markup=results_keyboard()
        )
    else:
        await message.answer(
            caption,
            reply_markup=results_keyboard()
        )


@router.callback_query(F.callback_data == "show_next")
async def show_next(callback: CallbackQuery, state: FSMContext):
    await show_next_car(callback.message, state)
    await callback.answer()


@router.callback_query(F.callback_data == "contact_manager")
async def stock_contact_manager(callback: CallbackQuery, state: FSMContext):
    data = await state.get_data()

    # якщо телефону ще нема — просимо
    if not data.get("phone"):
        await callback.message.answer(
            "Щоб менеджер міг з вами звʼязатися, поділіться номером телефону:",
            reply_markup=share_contact_keyboard()
        )
        await callback.answer()
        return

    await save_stock_request(callback.from_user, state)
    await callback.answer()


@router.message(F.contact)
async def receive_stock_phone(message: Message, state: FSMContext):
    await state.update_data(phone=message.contact.phone_number)
    await save_stock_request(message.from_user, state)


async def save_stock_request(user, state: FSMContext):
    data = await state.get_data()
    budget = parse_budget(data.get("budget"))

    cars = data.get("cars", [])
    index = max(data.get("index", 1) - 1, 0)
    car = cars[index] if cars else {}

    log = {
        "user": {
            "id": user.id,
            "username": data.get("phone") or user.username
        },
        "flow": "STOCK",
        "budget": budget,
        "preferences": {
            "model": data.get("model")
        },
        "car": {
            "title": car.get("title"),
            "price": car.get("price"),
            "url": car.get("details_url")
        }
    }

    reporter = GoogleSheetsReporter()
    reporter.log_request(log)

    await state.clear()
