# app/main.py
from __future__ import annotations

import asyncio
import logging
import sys

from aiogram import Bot
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode

from app.bootstrap import build_container
from app.bot.dispatcher import build_dispatcher
from app.config import settings

logging.basicConfig(level=logging.INFO, stream=sys.stdout)


async def main() -> None:
    container = build_container()

    bot = Bot(
        token=settings.bot_token,
        default=DefaultBotProperties(parse_mode=ParseMode.HTML),
    )

    dp = build_dispatcher(container)

    logging.info("🚀 Bot is starting...")

    try:
        await dp.start_polling(bot)
    finally:
        # Закриваємо ресурси акуратно і незалежно один від одного
        try:
            await bot.session.close()
        except Exception:
            pass

        try:
            await container.http.aclose()
        except Exception:
            pass

        try:
            # redis.asyncio.Redis підтримує aclose(); старі версії можуть не мати
            close = getattr(container.redis, "aclose", None)
            if callable(close):
                await close()
            else:
                container.redis.close()
        except Exception:
            pass


if __name__ == "__main__":
    asyncio.run(main())