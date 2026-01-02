import gspread
from google.oauth2.service_account import Credentials
from datetime import datetime
import os


class GoogleSheetsReporter:
    def __init__(self):
        creds_path = os.getenv("GOOGLE_SHEETS_CREDENTIALS")
        sheet_name = os.getenv("GOOGLE_SHEETS_NAME")
        worksheet_name = os.getenv("GOOGLE_SHEETS_WORKSHEET")

        if not creds_path or not sheet_name or not worksheet_name:
            raise RuntimeError("Google Sheets env vars are not set")

        scopes = [
            "https://www.googleapis.com/auth/spreadsheets",
            "https://www.googleapis.com/auth/drive",
        ]

        credentials = Credentials.from_service_account_file(
            creds_path,
            scopes=scopes
        )

        client = gspread.authorize(credentials)
        spreadsheet = client.open(sheet_name)
        self.sheet = spreadsheet.worksheet(worksheet_name)

    def log_request(self, data: dict):
    car = data.get("car") or {}

    request_title = (
        car.get("title")
        if car.get("title")
        else "Загальна заявка"
    )

    car_url = (
        car.get("url")
        if car.get("url")
        else "Немає конкретного авто"
    )

    phone_or_user = (
        data["user"].get("phone")
        or data["user"].get("username")
        or str(data["user"]["id"])
    )

    row = [
        datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        phone_or_user,
        request_title,
        car_url,
        "Не вказано",
    ]

    self.sheet.append_row(row, value_input_option="USER_ENTERED")

        self.sheet.append_row(row, value_input_option="USER_ENTERED")
