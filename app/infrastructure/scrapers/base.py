from __future__ import annotations
from abc import ABC, abstractmethod
from typing import List, Optional
from app.models.car import Car

class BaseScraper(ABC):
    @abstractmethod
    def search(self, budget_min: int = None, budget_max: int = None, limit: int = 5) -> List[Car]:
        """Повертає список об'єктів Car"""
        raise NotImplementedError