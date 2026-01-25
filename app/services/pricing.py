# app/application/services/pricing.py
from __future__ import annotations

from app.models.car import Car


class PricingService:
    def enrich(self, car: Car) -> Car:
        return car
