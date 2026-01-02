from aiogram import Dispatcher
from aiogram.fsm.storage.memory import MemoryStorage

# Імпортуємо всі наші роутери
from app.bot.handlers.start import router as start_router
from app.bot.handlers.lots import router as lots_router    # USA
from app.bot.handlers.stock import router as stock_router  # Stock
from app.bot.handlers.manager import router as manager_router

def build_dispatcher() -> Dispatcher:
    dp = Dispatcher(storage=MemoryStorage())

    # Реєструємо роутери
    # Порядок важливий! Специфічні хендлери вище, загальні нижче.
    dp.include_router(start_router)
    dp.include_router(lots_router)
    dp.include_router(stock_router)
    dp.include_router(manager_router)

    return dp