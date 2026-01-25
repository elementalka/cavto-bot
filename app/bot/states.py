#app/bot/states.py
from aiogram.fsm.state import State, StatesGroup


class LotSelection(StatesGroup):
    waiting_for_budget = State()
    waiting_for_model = State()
    browsing_lots = State()
    waiting_for_payment_type = State()
    waiting_for_phone = State()


class StockSelection(StatesGroup):
    waiting_for_budget = State()
    waiting_for_model = State()
    browsing_stock = State()
    waiting_for_payment_type = State()
    waiting_for_phone = State()


class ManagerFlow(StatesGroup):
    waiting_for_phone = State()

