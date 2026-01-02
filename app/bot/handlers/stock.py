from aiogram import Router, F, types
from aiogram.types import Message, CallbackQuery
from aiogram.fsm.context import FSMContext

from app.states import StockSelection
# Якщо файлу model_choice_keyboard ще немає - видали імпорт і закоментуй використання
from app.keyboards.navigation import results_keyboard, model_choice_keyboard
from app.keyboards.payment import get_payment_method_keyboard
from app.infrastructure.scrapers.cavto_stock import CavtoStockScraper
from app.utils.formatters import format_stock_car, parse_budget
from app.infrastructure.reporting.sheets import GoogleSheetsReporter

router = Router()
scraper = CavtoStockScraper()

@router.message(F.text == "🚙 Авто в наявності") 
async def start_stock_flow(message: Message, state: FSMContext):
    await state.clear()
    await state.set_state(StockSelection.waiting_for_budget)
    # Спростимо: просимо ввести бюджет текстом, без складної клавіатури
    await message.answer("🚙 <b>Авто в наявності</b>\n\nВкажіть бюджет (наприклад <b>15000</b>) або напишіть <b>'Всі'</b>:", parse_mode="HTML")

@router.message(StockSelection.waiting_for_budget)
async def stock_choose_budget(message: Message, state: FSMContext):
    await state.update_data(budget_raw=message.text)
    budget = parse_budget(message.text)
    await state.update_data(budget_parsed=budget)

    # Питаємо про модель (використовуємо інлайн клавіатуру)
    await message.answer(
        "Чи шукаєте ви конкретну модель?",
        reply_markup=model_choice_keyboard()
    )
    # Чекаємо натискання кнопки, стан не змінюємо поки що (або можна створити проміжний)

# --- Логіка "Є модель / Немає моделі" ---
@router.callback_query(F.data == "stock_model_yes")
async def stock_has_model_yes(callback: CallbackQuery, state: FSMContext):
    await state.set_state(StockSelection.browsing_stock) 
    await callback.message.answer("✍️ Введіть марку та модель (наприклад: BMW X5):")
    await callback.answer()

@router.message(StockSelection.browsing_stock, F.text)
async def stock_enter_model_and_search(message: Message, state: FSMContext):
    await state.update_data(model=message.text)
    await perform_stock_search(message, state)

@router.callback_query(F.data == "stock_model_no")
async def stock_has_model_no(callback: CallbackQuery, state: FSMContext):
    await state.update_data(model=None)
    await perform_stock_search(callback.message, state)
    await callback.answer()


async def perform_stock_search(message: Message, state: FSMContext):
    data = await state.get_data()
    budget = data.get("budget_parsed", {})
    model = data.get("model")

    status_msg = await message.answer("🔍 Шукаю авто...")
    
    cars = scraper.search(
        budget_min=budget.get("min"),
        budget_max=budget.get("max"),
        model=model,
        limit=10
    )
    
    await status_msg.delete()

    if not cars:
        await message.answer("❌ На жаль, нічого не знайдено. Спробуйте змінити параметри.")
        return

    await state.update_data(cars=cars, current_index=0)
    await state.set_state(StockSelection.browsing_stock) # Переконуємось, що ми в правильному стані
    await show_stock_car(message, state)


# --- Навігація ---
@router.callback_query(StockSelection.browsing_stock, F.data == "show_next")
async def show_next(callback: CallbackQuery, state: FSMContext):
    data = await state.get_data()
    index = data.get("current_index", 0) + 1
    cars = data.get("cars", [])
    if index >= len(cars):
        await callback.answer("Це все", show_alert=True)
        return
    await state.update_data(current_index=index)
    await show_stock_car(callback.message, state)
    await callback.answer()

@router.callback_query(StockSelection.browsing_stock, F.data == "show_prev")
async def show_prev(callback: CallbackQuery, state: FSMContext):
    data = await state.get_data()
    index = data.get("current_index", 0) - 1
    if index < 0:
        await callback.answer("Це початок", show_alert=True)
        return
    await state.update_data(current_index=index)
    await show_stock_car(callback.message, state)
    await callback.answer()


# --- Купівля ---
@router.callback_query(StockSelection.browsing_stock, F.data == "contact_manager")
async def stock_ask_payment(callback: CallbackQuery, state: FSMContext):
    await state.set_state(StockSelection.waiting_for_payment_type)
    await callback.message.answer("💼 Як плануєте купувати авто?", reply_markup=get_payment_method_keyboard())
    await callback.answer()

@router.callback_query(StockSelection.waiting_for_payment_type, F.data.startswith("payment_"))
async def finalize_stock_request(callback: CallbackQuery, state: FSMContext):
    payment_type = "Власні кошти" if callback.data == "payment_own" else "Кредит/Лізинг"
    
    data = await state.get_data()
    cars = data.get("cars", [])
    index = data.get("current_index", 0)
    car = cars[index] if cars else None # Це об'єкт Car
    user = callback.from_user

    if not car:
         await callback.answer("Помилка даних")
         return

    log_data = {
        "user": {"id": user.id, "username": user.username, "first_name": user.first_name},
        "flow": "STOCK",
        "budget": {"raw": data.get("budget_raw", "N/A")},
        "payment": payment_type,
        "car": {
            "title": car.title,
            "url": car.url,
            "price": car.price_usa or ""
        }
    }

    reporter = GoogleSheetsReporter()
    try:
        reporter.log_request(log_data)
        await callback.message.answer(f"✅ <b>Заявка на {car.title} прийнята!</b>\nМенеджер зв'яжеться з вами.", parse_mode="HTML")
    except Exception as e:
        print(f"Log Error: {e}")
        await callback.message.answer("✅ Заявка прийнята!")

    await state.clear()
    await callback.answer()


async def show_stock_car(message: Message, state: FSMContext):
    data = await state.get_data()
    cars = data.get("cars", [])
    car = cars[data.get("current_index", 0)]

    caption = format_stock_car(car)
    # Беремо перше фото
    photo = car.images[0] if car.images else None

    if photo:
        try:
            await message.answer_photo(photo=photo, caption=caption, reply_markup=results_keyboard(), parse_mode="HTML")
        except:
             await message.answer(caption, reply_markup=results_keyboard(), parse_mode="HTML")
    else:
        await message.answer(caption, reply_markup=results_keyboard(), parse_mode="HTML")