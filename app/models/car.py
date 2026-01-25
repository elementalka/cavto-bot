# app/models/car.py
from __future__ import annotations

from typing import Any
from pydantic import BaseModel, Field, ConfigDict


class Car(BaseModel):
    model_config = ConfigDict(extra="ignore")

    # =========================================================
    # Identity / routing
    # =========================================================
    source: str = Field(
        description="lots|stock|usa|ua — маркер джерела"
    )
    title: str
    url: str
    external_id: int | None = None

    # =========================================================
    # Specs
    # =========================================================
    year: int | None = None
    mileage_km: int | None = Field(
        default=None,
        description="Пробіг у км (нормалізований)"
    )
    fuel: str | None = None
    engine: str | None = None
    transmission: str | None = None
    drive: str | None = None

    # =========================================================
    # Pricing (NORMALIZED)
    # =========================================================

    # 🇺🇸 США — основний бюджет пошуку
    price_usd: int | None = Field(
        default=None,
        description="Ціна під ключ з США"
    )

    # 🇺🇦 Ринкова ціна в Україні (AUTO.RIA)
    price_market_usd: int | None = Field(
        default=None,
        description="Ринкова ціна в Україні (USD)"
    )

    # 💰 Вигода
    profit_usd: int | None = Field(
        default=None,
        description="price_market_usd - price_usd"
    )

    # 🇺🇦 STOCK (UA)
    price_uah: int | None = Field(
        default=None,
        description="Ціна авто в Україні (UAH, тільки STOCK)"
    )

    # =========================================================
    # Media / extra
    # =========================================================
    images: list[str] = Field(default_factory=list)
    extra: dict[str, Any] = Field(default_factory=dict)

    # =========================================================
    # LEGACY COMPATIBILITY (НЕ ЛАМАТИ)
    # =========================================================

    @property
    def price_usa(self) -> str | None:
        """
        Legacy:
        format_usa_car очікує рядок
        """
        return str(self.price_usd) if self.price_usd is not None else None

    @property
    def price_ua(self) -> str | None:
        """
        Legacy:
        - USA → price_market_usd
        - STOCK → price_uah
        """
        if self.price_uah is not None:
            return str(self.price_uah)
        if self.price_market_usd is not None:
            return str(self.price_market_usd)
        return None

    @property
    def profit(self) -> str | None:
        """
        Legacy:
        """
        return str(self.profit_usd) if self.profit_usd is not None else None

    @property
    def mileage(self) -> str | None:
        """
        Legacy:
        formatters очікують рядок
        """
        return str(self.mileage_km) if self.mileage_km is not None else None
