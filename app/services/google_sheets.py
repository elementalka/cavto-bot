from __future__ import annotations

import asyncio
from pathlib import Path

from google.oauth2.service_account import Credentials
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError
from tenacity import retry, retry_if_exception, stop_after_attempt, wait_exponential

from app.config import settings

SCOPES = ["https://www.googleapis.com/auth/spreadsheets"]


class GoogleSheetsService:
    def __init__(self) -> None:
        self._service = None

    async def append_lead(self, row: list[str]) -> bool:
        if not settings.google_sheets_id or not settings.google_service_account_file:
            return False
        try:
            await asyncio.to_thread(self._append_row, row)
        except Exception:
            return False
        return True

    def _get_service(self):
        if self._service is not None:
            return self._service
        credentials = self._load_credentials()
        if credentials is None:
            return None
        self._service = build("sheets", "v4", credentials=credentials, cache_discovery=False)
        return self._service

    def _load_credentials(self):
        path = Path(settings.google_service_account_file or "")
        if not path.exists():
            return None
        return Credentials.from_service_account_file(str(path), scopes=SCOPES)

    @retry(
        reraise=True,
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=0.7, min=0.7, max=6),
        retry=retry_if_exception(_is_retryable_error),
    )
    def _append_row(self, row: list[str]) -> None:
        service = self._get_service()
        if service is None:
            raise RuntimeError("Google Sheets credentials unavailable.")
        service.spreadsheets().values().append(
            spreadsheetId=settings.google_sheets_id,
            range=settings.google_sheets_range,
            valueInputOption="USER_ENTERED",
            insertDataOption="INSERT_ROWS",
            body={"values": [row]},
        ).execute()


def _is_retryable_error(error: Exception) -> bool:
    if isinstance(error, HttpError):
        status = error.resp.status
        return status in {429, 500, 502, 503, 504}
    return False
