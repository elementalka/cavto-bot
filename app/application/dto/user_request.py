from __future__ import annotations
from pydantic import BaseModel


class UserRequest(BaseModel):
    user_id: int
    source: str  # "lots" | "stock"
    budget_bucket: str  # "до 10", "10-15", "15-20", ...
    payment_type: str | None = None  # "cash" | "credit"
