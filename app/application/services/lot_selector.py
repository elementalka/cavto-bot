# app/application/services/lot_selector.py
from app.application.services.base_selector import BaseSelectorService


class LotSelectorService(BaseSelectorService):
    MAX_PAGES = 50