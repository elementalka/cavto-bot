# app/utils/phone.py
from __future__ import annotations

import re


_PHONE_RE = re.compile(r"\D+")


def normalize_phone(value: str | None) -> str | None:
    """
    Нормалізує номер телефону до формату +XXXXXXXXXX

    Приймає:
    - "+380 (67) 123-45-67"
    - "0671234567"
    - contact.phone_number

    Повертає:
    - "+380671234567"
    - None якщо некоректний
    """
    if not value:
        return None

    digits = _PHONE_RE.sub("", value)

    if not 10 <= len(digits) <= 15:
        return None

    return f"+{digits}"
