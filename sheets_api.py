"""
Google Sheets API — удаление строк.
Нужен credentials.json (Service Account) для удаления.
"""
import os
import re
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

_spreadsheet_raw = os.getenv("SPREADSHEET_ID", "").strip()
_match = re.search(r"/d/([a-zA-Z0-9_-]+)", _spreadsheet_raw)
SPREADSHEET_ID = _match.group(1) if _match else _spreadsheet_raw
_gid_match = re.search(r"[?&#]gid=(\d+)", _spreadsheet_raw)
SHEET_GID = int(_gid_match.group(1)) if _gid_match else 0
CREDENTIALS_FILE = os.getenv("GOOGLE_CREDENTIALS_FILE", "credentials.json")

_sheets_service = None


def _get_sheets_service():
    """Создаёт клиент Google Sheets API (для записи)."""
    global _sheets_service
    if _sheets_service is not None:
        return _sheets_service
    creds_path = Path(CREDENTIALS_FILE)
    if not creds_path.exists():
        return None
    from google.oauth2.service_account import Credentials
    from googleapiclient.discovery import build

    scopes = ["https://www.googleapis.com/auth/spreadsheets"]
    creds = Credentials.from_service_account_file(str(creds_path), scopes=scopes)
    _sheets_service = build("sheets", "v4", credentials=creds)
    return _sheets_service


def delete_row(sheet_row: int) -> bool:
    """
    Удаляет строку из таблицы. sheet_row — номер строки (1-based).
    Возвращает True при успехе, False если нет credentials.
    """
    service = _get_sheets_service()
    if service is None:
        return False

    request = {
        "requests": [
            {
                "deleteDimension": {
                    "range": {
                        "sheetId": SHEET_GID,
                        "dimension": "ROWS",
                        "startIndex": sheet_row - 1,
                        "endIndex": sheet_row,
                    }
                }
            }
        ]
    }
    service.spreadsheets().batchUpdate(
        spreadsheetId=SPREADSHEET_ID,
        body=request,
    ).execute()
    return True


def can_delete() -> bool:
    """Проверяет, доступно ли удаление (есть credentials)."""
    return _get_sheets_service() is not None
