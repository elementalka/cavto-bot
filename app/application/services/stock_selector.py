# app/application/services/stock_selector.py
from app.application.services.base_selector import BaseSelectorService


class StockSelectorService(BaseSelectorService):
    MAX_PAGES = 10