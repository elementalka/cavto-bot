from datetime import datetime
from pydantic import BaseModel


class LeadDTO(BaseModel):
    created_at: datetime
    user_id: int
    username: str | None = None
    phone: str | None = None 

    flow: str
    budget_raw: str | None
    payment_type: str | None
    car_title: str | None
    car_url: str | None
