import asyncio
import logging
import sys
from aiogram import Bot
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode

from app.config import settings
from app.bot.dispatcher import build_dispatcher

logging.basicConfig(level=logging.INFO, stream=sys.stdout)

async def main() -> None:
    bot = Bot(
        token=settings.bot_token,
        default=DefaultBotProperties(parse_mode=ParseMode.HTML)
    )
    
    dp = build_dispatcher()
    
    logging.info("🚀 Bot is starting...")
    
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())