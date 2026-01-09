from aiogram import Dispatcher
from aiogram.fsm.storage.redis import RedisStorage

from app.bootstrap import Container
from app.infrastructure.redis import create_redis

from app.bot.handlers.start import get_router as start_router_factory
from app.bot.handlers.lots import get_router as lots_router_factory
from app.bot.handlers.stock import get_router as stock_router_factory
from app.bot.handlers.manager import get_router as manager_router_factory


def build_dispatcher(container: Container) -> Dispatcher:
    redis = create_redis()
    storage = RedisStorage(redis=redis)

    dp = Dispatcher(storage=storage)

    dp.include_router(start_router_factory())
    dp.include_router(lots_router_factory(container))
    dp.include_router(stock_router_factory(container))
    dp.include_router(manager_router_factory(container))

    return dp
