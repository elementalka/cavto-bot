from aiogram import Router, F, types
from aiogram.types import Message, CallbackQuery
from aiogram.fsm.context import FSMContext

# Перевір, чи правильні шляхи імпорту у твоєму проекті
from app.states import LotSelection
from app.keyboards.navigation import results_keyboard
from app.keyboards.payment import get_payment_method_keyboard
from app.infrastructure.scrapers.cavto_lots import CavtoLotsScraper
from app.infrastructure.reporting.sheets import GoogleSheetsReporter
from app.utils.formatters import format_usa_car, parse_budget

router = Router()
scraper = CavtoLotsScraper()

# --- 1. Старт пошуку ---
@router.message(F.text == "🇺🇸 Авто з США")  # Перевір, щоб текст збігався з кнопкою меню
async def start_usa_flow(message: Message, state: FSMContext):
    await state.clear()
    await state.set_state(LotSelection.waiting_for_budget)
    await message.answer("🇺🇸 <b>Пошук авто з США</b>\n\nНапишіть ваш бюджет (наприклад: <b>12000</b> або <b>До 15000</b>):", parse_mode="HTML")

# --- 2. Обробка бюджету та пошук ---
@router.message(LotSelection.waiting_for_budget)
async def handle_budget(message: Message, state: FSMContext):
    budget_raw = message.text
    await state.update_data(budget_raw=budget_raw)
    
    budget = parse_budget(budget_raw)
    await state.update_data(budget_parsed=budget)

    status_msg = await message.answer("🔍 <b>Шукаю варіанти, зачекайте...</b>", parse_mode="HTML")

    # Викликаємо скрапер
    cars = scraper.search(budget_min=budget.get("min"), budget_max=budget.get("max"), limit=10)
    
    await status_msg.delete()

    if not cars:
        await message.answer("❌ Нічого не знайдено за таким бюджетом. Спробуйте іншу суму.")
        return

    # Зберігаємо знахідку в пам'ять (список об'єктів Car не завжди добре серіалізується в Redis, 
    # але для MemoryStorage це ок. Якщо буде помилка - треба буде зберігати dict)
    await state.update_data(cars=cars, current_index=0)
    await state.set_state(LotSelection.browsing_lots)
    
    await show_current_car(message, state)


# --- 3. Навігація ---
@router.callback_query(LotSelection.browsing_lots, F.data == "show_next")
async def show_next_car(callback: CallbackQuery, state: FSMContext):
    data = await state.get_data()
    index = data.get("current_index", 0) + 1
    cars = data.get("cars", [])

    if index >= len(cars):
        await callback.answer("Це останнє авто в списку", show_alert=True)
        return

    await state.update_data(current_index=index)
    await show_current_car(callback.message, state)
    await callback.answer()

@router.callback_query(LotSelection.browsing_lots, F.data == "show_prev")
async def show_prev_car(callback: CallbackQuery, state: FSMContext):
    data = await state.get_data()
    index = data.get("current_index", 0) - 1
    
    if index < 0:
        await callback.answer("Це перше авто", show_alert=True)
        return

    await state.update_data(current_index=index)
    await show_current_car(callback.message, state)
    await callback.answer()


# --- 4. Клік "Зв'язатися" ---
@router.callback_query(LotSelection.browsing_lots, F.data == "contact_manager")
async def ask_payment_method(callback: CallbackQuery, state: FSMContext):
    await state.set_state(LotSelection.waiting_for_payment_type)
    await callback.message.answer(
        text="💼 <b>Як ви плануєте придбати це авто?</b>",
        reply_markup=get_payment_method_keyboard(),
        parse_mode="HTML"
    )
    await callback.answer()


# --- 5. Фінал ---
@router.callback_query(LotSelection.waiting_for_payment_type, F.data.startswith("payment_"))
async def finalize_usa_request(callback: CallbackQuery, state: FSMContext):
    payment_type = "Власні кошти" if callback.data == "payment_own" else "Кредит/Лізинг"
    
    data = await state.get_data()
    cars = data.get("cars", [])
    index = data.get("current_index", 0)
    
    # ! ВАЖЛИВО: Отримуємо об'єкт Car
    current_car = cars[index] if cars else None
    user = callback.from_user

    if not current_car:
        await callback.message.answer("Помилка: авто не знайдено.")
        return

    # Формуємо лог, використовуючи атрибути класу (через крапку)
    log_data = {
        "user": {
            "id": user.id,
            "username": user.username or "",
            "first_name": user.first_name
        },
        "flow": "USA_LOTS",
        "budget": {
            "raw": data.get("budget_raw", "Не вказано")
        },
        "payment": payment_type,
        "car": {
            "title": current_car.title,
            "url": current_car.url,
            "price": current_car.price_usa or "N/A"
        }
    }

    reporter = GoogleSheetsReporter()
    try:
        reporter.log_request(log_data)
        await callback.message.answer(
            f"✅ <b>Заявку прийнято!</b>\n\n"
            f"🚘 {current_car.title}\n"
            f"💰 Оплата: {payment_type}\n\n"
            f"📞 Менеджер зв'яжеться з вами найближчим часом.",
            parse_mode="HTML"
        )
    except Exception as e:
        print(f"ERROR logging to sheets: {e}")
        await callback.message.answer("✅ Менеджер отримав ваш контакт!")

    await state.clear()
    await callback.answer()


async def show_current_car(message: Message, state: FSMContext):
    data = await state.get_data()
    cars = data.get("cars", [])
    index = data.get("current_index", 0)
    
    # Це об'єкт Car
    car = cars[index]
    caption = format_usa_car(car)

    # Беремо перше фото зі списку, якщо є
    photo_url = car.images[0] if car.images else None
    
    # Видаляємо попереднє (щоб не смітити), якщо це повідомлення від бота
    # (у цьому прикладі просто шлемо нове, щоб не ускладнювати)

    if photo_url:
        try:
            await message.answer_photo(
                photo=photo_url,
                caption=caption,
                reply_markup=results_keyboard(),
                parse_mode="HTML"
            )
        except Exception:
            # Якщо посилання на фото "бите"
            await message.answer(caption, reply_markup=results_keyboard(), parse_mode="HTML")
    else:
        await message.answer(caption, reply_markup=results_keyboard(), parse_mode="HTML")