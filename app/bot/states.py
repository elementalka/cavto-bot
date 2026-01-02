from aiogram.fsm.state import State, StatesGroup


class SearchFlow(StatesGroup):
    choose_flow = State()
    choose_budget = State()
    viewing_results = State()


class StockFlow(StatesGroup):
    choose_budget = State()    
    has_model = State()        
    enter_model = State()      
    viewing_results = State()   
