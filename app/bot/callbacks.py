# app/bot/callbacks.py
from enum import StrEnum

class CB(StrEnum):
    CONTACT_MANAGER = "contact_manager"
    SHOW_NEXT = "show_next"
    SHOW_PREV = "show_prev"
    GO_MENU = "go_menu"
    PAYMENT_OWN = "payment_own"
    PAYMENT_CREDIT = "payment_credit"
