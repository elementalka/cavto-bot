from app.parsers.cavto_usa import parse_cavto_usa
from app.parsers.cavto_ua import parse_cavto_ua


def parse_car(html: str, url: str):
    if "c-avto.com.ua" in url:
        return parse_cavto_usa(html, url)

    if "c-avto.cars.ua" in url:
        return parse_cavto_ua(html, url)

    raise ValueError("Unsupported site")
