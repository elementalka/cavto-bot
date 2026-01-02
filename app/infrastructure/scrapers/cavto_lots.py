import requests
import re
from bs4 import BeautifulSoup
from urllib.parse import urljoin
from typing import List

from app.infrastructure.scrapers.base import BaseScraper
from app.models.car import Car

class CavtoLotsScraper(BaseScraper):
    def __init__(self, base_url: str = "https://c-avto.com.ua"):
        self.base_url = base_url
        self.session = requests.Session()
        self.session.headers.update({
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36"
        })

    def search(self, budget_min: int = None, budget_max: int = None, limit: int = 5) -> List[Car]:
        search_url = urljoin(self.base_url, "/search/")
        
        # Параметри для GET запиту (на випадок якщо сайт їх прийме)
        params = {}
        if budget_min: params["p_min"] = budget_min
        if budget_max: params["p_max"] = budget_max

        try:
            resp = self.session.get(search_url, params=params, timeout=10)
            if resp.status_code != 200:
                return []
        except Exception as e:
            print(f"Error fetching USA lots: {e}")
            return []

        soup = BeautifulSoup(resp.text, "html.parser")
        items = soup.select("div.car") # Селектор з твого HTML
        
        cars_result = []

        for item in items:
            try:
                # --- Назва та Посилання ---
                name_tag = item.select_one("a.car_name")
                if not name_tag:
                    continue
                
                title = name_tag.get_text(strip=True)
                href = name_tag.get("href")
                full_link = urljoin(self.base_url, href)

                # --- Ціна ---
                price_container = item.select_one(".car_prices")
                price_tag = price_container.select_one("strong") if price_container else None
                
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

                # --- Деталі (Рік, Паливо, КПП) ---
                year = item.select_one(".car_year").get_text(strip=True) if item.select_one(".car_year") else None
                fuel = item.select_one(".car_fuel").get_text(strip=True) if item.select_one(".car_fuel") else None
                trans = item.select_one(".car_trans").get_text(strip=True) if item.select_one(".car_trans") else None
                engine = item.select_one(".car_eng").get_text(strip=True) if item.select_one(".car_eng") else None
                mileage = item.select_one(".car_odom").get_text(strip=True) if item.select_one(".car_odom") else None

                # --- Фото ---
                img_tag = item.select_one(".car_img img")
                images_list = []
                if img_tag:
                    src = img_tag.get("src") or img_tag.get("data-src")
                    if src:
                        images_list.append(urljoin(self.base_url, src))

                # Створюємо об'єкт Car
                car_obj = Car(
                    title=title,
                    url=full_link,
                    price_usa=price_str, # Основна ціна
                    year=year,
                    mileage=mileage,
                    fuel=fuel,
                    engine=engine,
                    transmission=trans,
                    images=images_list,
                    extra={"source": "usa", "price_int": price_int} # Дод. дані для логіки
                )

                cars_result.append(car_obj)

                if len(cars_result) >= limit:
                    break

            except Exception as e:
                continue

        return cars_result