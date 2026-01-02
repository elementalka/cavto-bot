import asyncio
from aiogram import Bot
from app.config import settings
from app.bot.dispatcher import build_dispatcher


async def main() -> None:
    bot = Bot(token=settings.bot_token)
    dp = build_dispatcher()
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
