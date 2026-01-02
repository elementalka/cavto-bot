import gspread
from google.oauth2.service_account import Credentials
from datetime import datetime
import logging

from app.config import settings

class GoogleSheetsReporter:
    def __init__(self):
        # з app/config.py
        creds_path = settings.google_sheets_credentials
        sheet_name = settings.google_sheets_name
        worksheet_name = settings.google_sheets_worksheet

        if not creds_path:
            raise RuntimeError("Google Sheets credentials path is not set in config")

        scopes = [
            "https://www.googleapis.com/auth/spreadsheets",
            "https://www.googleapis.com/auth/drive",
        ]

        try:
            credentials = Credentials.from_service_account_file(
                creds_path,
                scopes=scopes
            )
            client = gspread.authorize(credentials)
            spreadsheet = client.open(sheet_name)
            self.sheet = spreadsheet.worksheet(worksheet_name)
            logging.info(f"✅ Connected to Google Sheet: {sheet_name} / {worksheet_name}")
        except Exception as e:
            logging.error(f"❌ Failed to connect to Google Sheets: {e}")
            # Можна кинути помилку, щоб бот впав, або залишити, щоб працював без логів
            raise e

    def log_request(self, data: dict):
        """
        data очікується у форматі:
        {
            "user": {"id": 123, "username": "...", "first_name": "..."},
            "flow": "USA_LOTS",
            "budget": {"raw": "10000-15000"},
            "payment": "Власні кошти",
            "car": {"url": "...", "title": "..."}
        }
        """
        
        # Безпечне отримання даних (щоб не падало, якщо чогось немає)
        user_data = data.get("user", {})
        budget_data = data.get("budget", {})
        car_data = data.get("car", {})

        row = [
            datetime.now().strftime("%Y-%m-%d %H:%M:%S"),  # A: Date
            str(user_data.get("id", "")),                  # B: User ID
            f"@{user_data.get('username', 'NoUsername')}", # C: Username
            data.get("flow", "Unknown"),                   # D: Flow
            budget_data.get("raw", "Не вказано"),          # E: Budget
            data.get("payment", "Не обрано"),              # F: Payment (Власні/Кредит)
            car_data.get("url", "https://c-avto.com.ua")   # G: Car Link
        ]

        try:
            self.sheet.append_row(row, value_input_option="USER_ENTERED")
            logging.info(f"📝 Row logged for user {user_data.get('id')}")
        except Exception as e:
            logging.error(f"❌ Failed to append row: {e}")