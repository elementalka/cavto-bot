import requests
from bs4 import BeautifulSoup
from urllib.parse import urljoin


class CavtoStockScraper:
    def __init__(self, base_url: str = "http://c-avto.cars.ua"):
        self.base_url = base_url
        self.session = requests.Session()
        self.session.headers.update({
            "User-Agent": "Mozilla/5.0"
        })

    def search(self, budget: str = None, model: str = None, limit: int = 1):
        """
        Повертає список авто у форматі dict для format_stock_car
        """
        # ⚠️ на першому етапі беремо останні авто з каталогу
        catalog_url = self.base_url
        response = self.session.get(catalog_url, timeout=15)

        if response.status_code != 200:
            return []

        soup = BeautifulSoup(response.text, "html.parser")

        # 🔹 посилання на авто (формат /kupit-c-avto-... )
        links = soup.select('a[href^="/kupit-c-avto"]')

        cars = []
        seen = set()

        for link in links:
            href = link.get("href")
            if not href or href in seen:
                continue

            seen.add(href)
            car_url = urljoin(self.base_url, href)

            car = self._parse_car_page(car_url)
            if not car:
                continue

            # 🔍 фільтр по моделі (якщо задано)
            if model:
                if model.lower() not in car["title"].lower():
                    continue

            # 💰 фільтр по бюджету (поки евристично)
            if budget and not self._match_budget(budget, car.get("price")):
                continue

            cars.append(car)
            if len(cars) >= limit:
                break

        return cars

    def _parse_car_page(self, url: str) -> dict | None:
        response = self.session.get(url, timeout=15)
        if response.status_code != 200:
            return None

        soup = BeautifulSoup(response.text, "html.parser")

        # 🔹 Назва
        title_row = soup.select_one("table.ui.table tr td.value")
        title = title_row.get_text(strip=True) if title_row else "Авто"

        # 🔹 Фото (перше з gallery)
        image_tag = soup.select_one(".gallery img")
        image = None
        if image_tag:
            image = image_tag.get("src") or image_tag.get("data-src")
            if image:
                image = urljoin(self.base_url, image)

        # 🔹 Таблиця характеристик
        data = {}
        for row in soup.select("table.ui.table tr"):
            name = row.select_one("td.name")
            value = row.select_one("td.value")
            if name and value:
                data[name.get_text(strip=True)] = value.get_text(strip=True)

        # 🔹 Ціна ($)
        price = data.get("Цена")
        if price:
            price = price.split("$")[-1].strip()

        return {
            "title": title,
            "price": price,
            "year": data.get("Год выпуска"),
            "mileage": data.get("Пробег", "").replace("тыс.", "").strip(),
            "fuel": data.get("Двигатель", ""),
            "transmission": data.get("Коробка передач"),
            "color": data.get("Цвет"),
            "city": data.get("Город"),
            "details_url": url,
            "image": image
        }

    def _match_budget(self, budget_text: str, price_text: str | None) -> bool:
        """
        Примітивна перевірка бюджету (тимчасово)
        """
        if not price_text:
            return False

        try:
            price = int(price_text.replace(" ", ""))
        except ValueError:
            return True

        if "До" in budget_text:
            max_price = int(budget_text.replace("До", "").replace("$", "").replace(" ", ""))
            return price <= max_price

        if "–" in budget_text:
            low, high = budget_text.replace("$", "").split("–")
            return int(low.strip()) <= price <= int(high.strip())

        if "+" in budget_text:
            min_price = int(budget_text.replace("$", "").replace("+", "").strip())
            return price >= min_price

        return True
