from dataclasses import dataclass, field
from typing import List, Optional, Dict, Any


@dataclass
class Car:
    title: str
    url: str

    price_usa: Optional[str] = None
    price_ua: Optional[str] = None
    profit: Optional[str] = None

    year: Optional[str] = None
    mileage: Optional[str] = None
    fuel: Optional[str] = None
    engine: Optional[str] = None
    transmission: Optional[str] = None
    drive: Optional[str] = None

    images: List[str] = field(default_factory=list)
    extra: Dict[str, Any] = field(default_factory=dict)
