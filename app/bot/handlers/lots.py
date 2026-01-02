from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from aiogram.fsm.context import FSMContext

from app.bot.states import SearchFlow
from app.bot.keyboards.navigation import manager_keyboard
from app.infrastructure.scrapers.cavto_lots import CavtoLotsScraper
from app.utils.formatters import format_usa_car
from app.bot.keyboards.navigation import results_keyboard
from app.bot.keyboards.navigation import share_contact_keyboard
from app.infrastructure.reporting.sheets import GoogleSheetsReporter
from app.utils.formatters import parse_budget

router = Router()


@router.message(F.text == "🚗 Авто з США")
async def start_usa_flow(message: Message, state: FSMContext):
    await state.clear()
    await state.set_state(SearchFlow.choose_budget)

    await message.answer(
        "Оберіть бюджет для підбору авто з США:",
        reply_markup=None
    )


@router.message(SearchFlow.choose_budget)
async def handle_budget(message: Message, state: FSMContext):
    budget_text = message.text

    await state.update_data(budget=budget_text)
    await state.set_state(SearchFlow.viewing_results)

    scraper = CavtoLotsScraper()
cars = scraper.search(limit=5)

if not cars:
    await message.answer("❌ Нічого не знайдено.")
    return

await state.update_data(cars=cars, index=0)
await show_car(message, state)

    caption = format_usa_car(car)

    if car.get("image"):
        await message.answer_photo(
            photo=car["image"],
            caption=caption,
            reply_markup=manager_keyboard()
        )
    else:
        await message.answer(
            caption,
            reply_markup=manager_keyboard()
        )


@router.callback_query(F.callback_data == "contact_manager")
async def contact_manager(callback: CallbackQuery, state: FSMContext):
    data = await state.get_data()

    # якщо телефону ще нема — просимо
    if not data.get("phone"):
        await callback.message.answer(
            "Щоб менеджер міг з вами звʼязатися, поділіться номером телефону:",
            reply_markup=share_contact_keyboard()
        )
        await callback.answer()
        return

    await save_usa_request(callback, state)
    await callback.answer()

reporter = GoogleSheetsReporter()
reporter.log_request(log)

    await callback.message.answer(
        "📞 Менеджер отримав ваш запит і скоро з вами звʼяжеться."
    )
    await state.clear()
    await callback.answer()

@router.message(F.contact)
async def receive_phone(message: Message, state: FSMContext):
    await state.update_data(phone=message.contact.phone_number)
    await save_usa_request(message, state)

@router.callback_query(F.callback_data == "go_back")
async def go_back(callback: CallbackQuery, state: FSMContext):
    await state.clear()
    await callback.message.answer("Повертаємось у головне меню.")
    await callback.answer()
    
@router.callback_query(F.callback_data == "show_next")
async def show_next(callback: CallbackQuery, state: FSMContext):
    await show_car(callback.message, state)
    await callback.answer()

async def show_car(message, state: FSMContext):
    data = await state.get_data()
    cars = data["cars"]
    index = data["index"]

    if index >= len(cars):
        await message.answer("Це всі доступні варіанти.")
        return

    car = cars[index]
    caption = format_usa_car(car)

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
        async def save_usa_request(source, state: FSMContext):
    data = await state.get_data()
    budget = parse_budget(data.get("budget"))

    cars = data.get("cars", [])
    index = max(data.get("index", 1) - 1, 0)
    car = cars[index] if cars else {}

    log = {
        "user": {
            "id": source.from_user.id,
            "username": data.get("phone") or source.from_user.username
        },
        "flow": "USA",
        "budget": budget,
        "preferences": {
            "model": None
        },
        "car": {
            "title": car.get("title"),
            "price": car.get("price_usa"),
            "url": car.get("details_url")
        }
    }

    reporter = GoogleSheetsReporter()
    reporter.log_request(log)

    await source.answer(
        "✅ Дякуємо! Менеджер уже отримав ваш запит і звʼяжеться з вами найближчим часом."
    )

    await state.clear()