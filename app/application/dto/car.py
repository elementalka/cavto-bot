from __future__ import annotations
from pydantic import BaseModel, HttpUrl, Field


class CarCard(BaseModel):
    source: str = Field(description="lots|stock")
    title: str
    url: HttpUrl

    year: int | None = None
    mileage: str | None = None
    engine: str | None = None
    transmission: str | None = None

    price_usa: str | None = None
    price_ua: str | None = None

    image_url: HttpUrl | None = None
