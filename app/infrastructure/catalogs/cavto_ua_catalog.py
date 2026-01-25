from __future__ import annotations

import json
from pathlib import Path


class CavtoUaCatalog:
    def __init__(self, path: str | Path) -> None:
        with open(path, "r", encoding="utf-8") as f:
            raw: dict[str, int] = json.load(f)

        self._brands = {k.strip().lower(): v for k, v in raw.items()}

    def get_brand_id(self, brand: str | None) -> int | None:
        if not brand:
            return None
        return self._brands.get(brand.strip().lower())
