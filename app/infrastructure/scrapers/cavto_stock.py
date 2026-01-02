import requests
import re
from bs4 import BeautifulSoup
from urllib.parse import urljoin
from typing import List

from app.infrastructure.scrapers.base import BaseScraper
from app.models.car import Car

class CavtoStockScraper(BaseScraper):
    def __init__(self, base_url: str = "http://c-avto.cars.ua"):
        self.base_url = base_url
        self.session = requests.Session()
        self.session.headers.update({
            "User-Agent": "Mozilla/5.0"
        })

    def search(self, budget_min: int = None, budget_max: int = None, model: str = None, limit: int = 5) -> List[Car]:
        try:
            resp = self.session.get(self.base_url, timeout=10)
            if resp.status_code != 200:
                return []
        except Exception:
            return []

        soup = BeautifulSoup(resp.text, "html.parser")
        cards = soup.select(".ui.car.card")
        
        cars_result = []
        
        for card in cards:
            try:
                # --- Назва ---
                header_link = card.select_one("div.content a.header")
                if not header_link:
                    continue

                title = header_link.get_text(strip=True)
                href = header_link.get("href")
                full_link = urljoin(self.base_url, href)

                # --- Ціна ---
                price_tag = card.select_one(".ui.header.red")
                price_str = "Уточнюйте"
                price_int = 0

                if price_tag:
                    price_str = price_tag.get_text(strip=True)
                    clean_price = re.sub(r"[^\d]", "", price_str)
                    if clean_price:
                        price_int = int(clean_price)

                # --- Фільтрація ---
                if budget_min and price_int < budget_min:
                    continue
                if budget_max and price_int > budget_max:
                    continue
                if model and model.lower() not in title.lower():
                    continue

                # --- Опис (в HTML це один рядок "2016, 112 тыс. км...") ---
                desc_tag = card.select_one(".description")
                desc_text = desc_tag.get_text(strip=True) if desc_tag else ""
                
                # Спробуємо розбити опис на частини, якщо вийде
                # Приклад: "2016, 112 тыс. км, Бензин, 2.5 л, Автомат"
                parts = [p.strip() for p in desc_text.split(',')]
                year = parts[0] if len(parts) > 0 else None
                # Інші поля можна спробувати дістати за індексом або регулярками, 
                # але для надійності поки лишимо в extra або розберемо базово:
                
                # --- Фото ---
                img_tag = card.select_one(".image img")
                images_list = []
                if img_tag:
                    src = img_tag.get("src")
                    if src:
                        images_list.append(urljoin(self.base_url, src))

                car_obj = Car(
                    title=title,
                    url=full_link,
                    price_usa=price_str,
                    year=year,
                    images=images_list,
                    # Зберігаємо сирий опис, бо там все в купі
                    extra={
                        "source": "stock", 
                        "description": desc_text,
                        "price_int": price_int
                    }
                )

                cars_result.append(car_obj)

                if len(cars_result) >= limit:
                    break

            except Exception:
                continue

        return cars_result