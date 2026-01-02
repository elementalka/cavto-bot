import requests
from bs4 import BeautifulSoup
from urllib.parse import urljoin


class CavtoLotsScraper:
    def __init__(self, base_url: str = "https://c-avto.com.ua"):
        self.base_url = base_url
        self.session = requests.Session()
        self.session.headers.update({
            "User-Agent": "Mozilla/5.0"
        })

    def search(self, budget: str = None, model: str = None, limit: int = 1):
        """
        Повертає список USA-лотів у форматі dict для format_usa_car
        """
        catalog_url = self.base_url
        resp = self.session.get(catalog_url, timeout=15)
        if resp.status_code != 200:
            return []

        soup = BeautifulSoup(resp.text, "html.parser")

        # Посилання на лоти виду /audi-a6-30-premium-188203.htm
        links = soup.select('a[href$=".htm"]')

        cars = []
        seen = set()

        for a in links:
            href = a.get("href")
            if not href or href in seen:
                continue

            seen.add(href)
            car_url = urljoin(self.base_url, href)

            car = self._parse_lot_page(car_url)
            if not car:
                continue

            # Фільтр по моделі (якщо задано)
            if model and model.lower() not in car["title"].lower():
                continue

            # Фільтр по бюджету (ціна під ключ з США)
            if budget and not self._match_budget(budget, car.get("price_usa")):
                continue

            cars.append(car)
            if len(cars) >= limit:
                break

        return cars

    def _parse_lot_page(self, url: str) -> dict | None:
        resp = self.session.get(url, timeout=15)
        if resp.status_code != 200:
            return None

        soup = BeautifulSoup(resp.text, "html.parser")

        # 🔹 Назва (ALT першого зображення або заголовок)
        title = None
        img_main = soup.select_one("#gallery img")
        if img_main:
            title = img_main.get("alt")
        if not title:
            title = soup.title.get_text(strip=True) if soup.title else "Авто з США"

        # 🔹 Галерея — беремо перше фото
        image = None
        if img_main:
            image = img_main.get("src")
            if image:
                image = urljoin(self.base_url, image)

        # 🔹 Блок характеристик
        data = {}
        for span in soup.select(".product_info span"):
            text = span.get_text(" ", strip=True)
            if "Марка" in text:
                data["brand"] = span.select_one("strong").get_text(strip=True)
            elif "Модель" in text:
                data["model"] = span.select_one("strong").get_text(strip=True)
            elif "Рік" in text:
                data["year"] = span.select_one("strong").get_text(strip=True)
            elif "Паливо" in text:
                data["fuel"] = span.select_one("strong").get_text(strip=True)
            elif "Пробіг" in text:
                data["mileage"] = span.select_one("strong").get_text(strip=True)
            elif "Обсяг" in text:
                data["engine"] = span.select_one("strong").get_text(strip=True)
            elif "Тип КПП" in text:
                data["transmission"] = span.select_one("strong").get_text(strip=True)
            elif "Привід" in text:
                data["drive"] = span.select_one("strong").get_text(strip=True)
            elif "Стан" in text:
                data["condition"] = span.select_one("strong").get_text(strip=True)
            elif "Ушкодження" in text:
                data["damage"] = span.select_one("strong").get_text(strip=True)

        # 🔹 Ціни
        price_usa = None
        price_ua = None
        benefit = None

        price_usa_tag = soup.select_one(".price_usa")
        if price_usa_tag:
            price_usa = price_usa_tag.get_text(strip=True).replace("$", "").replace(" ", "")

        price_ua_tag = soup.select_one(".price_ua")
        if price_ua_tag:
            price_ua = price_ua_tag.get_text(strip=True).replace("$", "").replace(" ", "")

        benefit_tag = soup.select_one(".car_a strong")
        if benefit_tag:
            benefit = benefit_tag.get_text(strip=True).replace("$", "").replace(" ", "")

        return {
            "title": f"{data.get('brand', '')} {data.get('model', '')}".strip() or title,
            "price_usa": price_usa,
            "price_ua": price_ua,
            "benefit": benefit,
            "mileage": data.get("mileage"),
            "year": data.get("year"),
            "fuel": data.get("fuel"),
            "engine": data.get("engine"),
            "transmission": data.get("transmission"),
            "drive": data.get("drive"),
            "condition": data.get("condition"),
            "damage": data.get("damage"),
            "details_url": url,
            "image": image
        }

    def _match_budget(self, budget_text: str, price_text: str | None) -> bool:
        if not price_text:
            return False

        try:
            price = int(price_text)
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
