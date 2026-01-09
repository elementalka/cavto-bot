from __future__ import annotations

import asyncio
import logging
from datetime import datetime

import gspread
from google.oauth2.service_account import Credentials

from app.config import settings
from app.application.dto.lead import LeadDTO


class GoogleSheetsService:
    def __init__(self) -> None:
        self._sheet = None

    async def append_lead(self, lead: LeadDTO) -> bool:
        try:
            await asyncio.to_thread(self._append_sync, lead)
            return True
        except Exception as e:
            logging.error(f"❌ Google Sheets error: {e}")
            return False

    # ---------------- private ----------------

    def _get_sheet(self):
        if self._sheet is not None:
            return self._sheet

        creds_path = settings.google_sheets_credentials
        if not creds_path:
            raise RuntimeError("Google Sheets credentials path is not set")

        scopes = [
            "https://www.googleapis.com/auth/spreadsheets",
            "https://www.googleapis.com/auth/drive",
        ]

        credentials = Credentials.from_service_account_file(
            creds_path,
            scopes=scopes,
        )

        client = gspread.authorize(credentials)
        spreadsheet = client.open(settings.google_sheets_name)
        self._sheet = spreadsheet.worksheet(settings.google_sheets_worksheet)

        logging.info(
            f"✅ Connected to Google Sheet: "
            f"{settings.google_sheets_name} / {settings.google_sheets_worksheet}"
        )

        return self._sheet

    def _append_sync(self, lead: LeadDTO) -> None:
        sheet = self._get_sheet()

        row = [
            lead.created_at.strftime("%Y-%m-%d %H:%M:%S"),
            str(lead.user_id),
            f"@{lead.username}" if lead.username else "",
            lead.phone or "",
            lead.flow,
            lead.budget_raw or "",
            lead.payment_type or "",
            lead.car_title or "",
            lead.car_url or "",
        ]

        sheet.append_row(row, value_input_option="USER_ENTERED")
