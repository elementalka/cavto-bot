from aiogram import Router, F
from aiogram.fsm.context import FSMContext
from aiogram.types import Message, CallbackQuery

# Імпортуємо клавіатури (ми їх перевіримо на наступному кроці)
from app.bot.keyboards.main_menu import main_menu_kb
# Якщо у тебе немає окремого файлу для inline, створимо його або замінимо на navigation
# Поки залишаю як у тебе, але перевіримо цей імпорт пізніше:
from app.bot.keyboards.main_menu import start_cta_kb 

from app.config import settings

router = Router()

@router.message(F.text == "/start")
async def start_cmd(message: Message, state: FSMContext) -> None:
    # Завжди очищуємо стан на старті
    await state.clear()
    
    caption = (
        "<b>АВТО ІЗ США З ВИГОДОЮ ДО 40%</b>\n"
        "від ринкової ціни в Україні\n\n"
        "Пройдіть тест і отримайте професійну консультацію "
        "з ціною на автомобіль мрії 👇"
    )
    
    # Використовуємо answer_photo, якщо є банер, або answer, якщо немає
    try:
        await message.answer_photo(
            photo=str(settings.start_banner_url),
            caption=caption,
            reply_markup=start_cta_kb(),
        )
    except Exception:
        # Fallback якщо картинка не вантажиться
        await message.answer(caption, reply_markup=start_cta_kb())


# Обробка кнопки "Пройти тест / Підібрати авто"
@router.callback_query(F.data == "start_selection")
async def start_selection(callback: CallbackQuery, state: FSMContext) -> None:
    await callback.answer()
    
    # Відправляємо головне меню
    await callback.message.answer(
        "Вітаємо в чат-боті компанії C AVTO.\nОберіть потрібний розділ 👇",
        reply_markup=main_menu_kb(),
    )
    # Можна видалити кнопку "Почати", щоб не клікали двічі
    await callback.message.edit_reply_markup(reply_markup=None)


@router.message(F.text.in_({"ℹ️ Про нас", "Про нас"}))
async def about(message: Message) -> None:
    text = (
        "<b>C AVTO</b> — ваш надійний партнер у світі авто.\n\n"
        "🇺🇸 <b>США:</b> Викуп та доставка «під ключ».\n"
        "🇺🇦 <b>В наявності:</b> Автомайданчик перевірених авто.\n\n"
        "📞 Контакти: +380XX-XXX-XX-XX"
    )
    await message.answer(text)


@router.message(F.text.in_({"⭐ Відгуки", "Відгуки"}))
async def reviews(message: Message) -> None:
    # Тут можна дати посилання на Instagram або канал
    await message.answer(
        "💬 Читайте відгуки наших клієнтів у Instagram Highlights:\n"
        "https://instagram.com/c_avto_ua"
    )