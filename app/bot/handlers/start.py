from aiogram import Router, F
from aiogram.fsm.context import FSMContext
from aiogram.types import Message, CallbackQuery

from app.bot.keyboards.inline import start_cta_kb
from app.bot.keyboards.main_menu import main_menu_kb
from app.bot.states import BotFlow
from app.config import settings

router = Router()


@router.message(F.text == "/start")
async def start_cmd(message: Message, state: FSMContext) -> None:
    await state.clear()
    caption = (
        "АВТО ІЗ США З ВИГОДОЮ ДО 40%\n"
        "від ринкової ціни в Україні\n\n"
        "Пройдіть тест і отримайте професійну консультацію\n"
        "з ціною на автомобіль мрії"
    )
    await message.answer_photo(
        photo=str(settings.start_banner_url),
        caption=caption,
        reply_markup=start_cta_kb(),
    )


@router.callback_query(F.data == "start_selection")
async def start_selection(callback: CallbackQuery, state: FSMContext) -> None:
    await callback.answer()
    await state.set_state(BotFlow.main_menu)
    await callback.message.answer(
        "Вітаємо в чат-боті компанії C AVTO.\nОберіть потрібний розділ 👇",
        reply_markup=main_menu_kb(),
    )
    await callback.message.edit_reply_markup(reply_markup=None)


@router.message(F.text == "ℹ️ Про нас")
async def about(message: Message) -> None:
    await message.answer("C AVTO — підбір авто з США та авто в наявності. Напишіть, що шукаєте.")


@router.message(F.text == "⭐ Відгуки")
async def reviews(message: Message) -> None:
    await message.answer("Відгуки: (тут буде посилання/розділ з сайту або збірка).")
