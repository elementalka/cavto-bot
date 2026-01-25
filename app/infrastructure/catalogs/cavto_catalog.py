# app/infrastructure/catalogs/cavto_catalog.py
from __future__ import annotations

import json
from pathlib import Path
from typing import Any


DATA_DIR = Path(__file__).resolve().parents[2] / "data"


def _load_json(path: Path) -> dict[str, Any]:
    if not path.exists():
        return {}
    with path.open("r", encoding="utf-8") as f:
        data = json.load(f)
    return data if isinstance(data, dict) else {}


def _norm(value: str | None) -> str | None:
    if value is None:
        return None
    v = str(value).strip().lower()
    return v or None


def _looks_like_id(value: str | None) -> bool:
    v = _norm(value)
    return bool(v and v.isdigit())


def _load_models_nested(path: Path) -> dict[tuple[str, str], str]:
    """
    Очікуваний формат JSON:
      {
        "toyota": { "camry": 123, "corolla": 456 },
        "bmw": { "x5": "999" }
      }
    """
    raw = _load_json(path)
    out: dict[tuple[str, str], str] = {}

    for brand_key, models in raw.items():
        b = _norm(brand_key)
        if not b or not isinstance(models, dict):
            continue

        for model_key, model_id in models.items():
            m = _norm(model_key)
            if not m:
                continue
            out[(b, m)] = str(model_id)

    return out


class CavtoCatalog:
    """
    Каталог для c-avto.

    Відповідальність:
    - brand → id
    - model → id (опційно, якщо є файл моделей)
    """

    def __init__(self) -> None:
        # ===============================
        # USA
        # ===============================
        self._usa_brands: dict[str, str] = {
            _norm(k): str(v)
            for k, v in _load_json(DATA_DIR / "cavto_usa_brands.json").items()
            if _norm(k)
        }

        # models (optional): data/cavto_usa_models.json
        self._usa_models: dict[tuple[str, str], str] = _load_models_nested(
            DATA_DIR / "cavto_usa_models.json"
        )

        # ===============================
        # UA (може знадобитися в майбутньому)
        # ===============================
        self._ua_brands: dict[str, str] = {
            _norm(k): str(v)
            for k, v in _load_json(DATA_DIR / "cavto_ua_brands.json").items()
            if _norm(k)
        }

        self._ua_models: dict[tuple[str, str], str] = _load_models_nested(
            DATA_DIR / "cavto_ua_models.json"
        )

    # =====================================================
    # USA
    # =====================================================

    def get_usa_brand_id(self, brand: str | None) -> str | None:
        if not brand:
            return None
        if _looks_like_id(brand):
            return str(_norm(brand))
        return self._usa_brands.get(_norm(brand))

    def get_usa_model_id(self, brand: str | None, model: str | None) -> str | None:
        b = _norm(brand)
        m = _norm(model)
        if not b or not m:
            return None
        return self._usa_models.get((b, m))

    # =====================================================
    # UA
    # =====================================================

    def get_ua_brand_id(self, brand: str | None) -> str | None:
        if not brand:
            return None
        if _looks_like_id(brand):
            return str(_norm(brand))
        return self._ua_brands.get(_norm(brand))

    def get_ua_model_id(self, brand: str | None, model: str | None) -> str | None:
        b = _norm(brand)
        m = _norm(model)
        if not b or not m:
            return None
        return self._ua_models.get((b, m))