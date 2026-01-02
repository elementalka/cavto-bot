from aiogram.fsm.state import State, StatesGroup

class LotSelection(StatesGroup):
    # Флоу для USA ("Під замовлення")
    waiting_for_budget = State()
    browsing_lots = State()
    waiting_for_payment_type = State()  # 👈 Додано для кроку "Власні/Кредит"

class StockSelection(StatesGroup):
    # Флоу для Stock ("В наявності")
    waiting_for_budget = State()
    browsing_stock = State()
    waiting_for_payment_type = State()  # 👈 Додано для кроку "Власні/Кредит"

class ManagerFlow(StatesGroup):
    # Флоу виклику менеджера
    waiting_for_phone = State()