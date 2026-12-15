import os
import time
from pathlib import Path
import gspread
from dotenv import load_dotenv
from requests.exceptions import RequestException

BASE_DIR = Path(__file__).resolve().parents[2]
ENV_PATH = BASE_DIR / ".env"

FIELDS = ("invoice_number", "date", "supplier", "total")
TRANSIENT_ERRORS = (ConnectionError, TimeoutError, OSError, RequestException)


def _get_sheets_config() -> tuple[Path, str, str]:
    load_dotenv(ENV_PATH, override=True)

    raw_creds = (os.getenv("GOOGLE_CREDENTIALS_PATH") or "").strip()
    sheet_id = (os.getenv("GOOGLE_SHEET_ID") or "").strip()
    worksheet_name = (os.getenv("GOOGLE_WORKSHEET") or "Sheet1").strip()

    if not raw_creds:
        raise FileNotFoundError("GOOGLE_CREDENTIALS_PATH is missing from .env")

    creds_path = Path(raw_creds)
    if not creds_path.is_absolute():
        creds_path = BASE_DIR / creds_path

    if not creds_path.exists():
        raise FileNotFoundError(
            f"Google service account credentials file not found: {creds_path}"
        )

    if not sheet_id:
        raise ValueError("GOOGLE_SHEET_ID is missing from .env")

    return creds_path, sheet_id, worksheet_name


def get_sheet_url(sheet_id: str) -> str:
    return f"https://docs.google.com/spreadsheets/d/{sheet_id}"


def _open_worksheet(max_attempts: int = 3):
    creds_path, sheet_id, worksheet_name = _get_sheets_config()
    last_exc = None

    for attempt in range(1, max_attempts + 1):
        try:
            client = gspread.service_account(filename=str(creds_path))
            spreadsheet = client.open_by_key(sheet_id)
            worksheet = spreadsheet.worksheet(worksheet_name)
            return worksheet, sheet_id
        except TRANSIENT_ERRORS as exc:
            last_exc = exc
            if attempt < max_attempts:
                time.sleep(0.5 * attempt)

    raise last_exc


def _to_row(data: dict) -> list[str]:
    return [
        "" if data.get(field) is None else str(data.get(field, "")).strip()
        for field in FIELDS
    ]


def _append_with_safe_retry(rows: list[list[str]], max_attempts: int = 3) -> str:
    last_exc = None

    for attempt in range(1, max_attempts + 1):
        try:
            worksheet, sheet_id = _open_worksheet()
            worksheet.append_rows(rows, value_input_option="RAW")
            return sheet_id
        except TRANSIENT_ERRORS as exc:
            last_exc = exc
            if attempt < max_attempts:
                time.sleep(0.5 * attempt)
                # Before retrying, check if the rows already landed on the sheet
                try:
                    worksheet, sheet_id = _open_worksheet(max_attempts=2)
                    all_values = worksheet.get_all_values()
                    if len(all_values) >= len(rows) and all_values[-len(rows):] == rows:
                        return sheet_id
                except Exception:
                    pass

    raise last_exc


def append_receipt(data: dict) -> dict:
    row = _to_row(data)
    sheet_id = _append_with_safe_retry([row])
    return {
        "message": "Receipt added to Google Sheets successfully",
        "sheet_url": get_sheet_url(sheet_id),
    }


def append_receipts(records: list[dict]) -> dict:
    if not records:
        raise ValueError("No records to export")

    rows = [_to_row(record) for record in records]
    sheet_id = _append_with_safe_retry(rows)
    return {
        "message": f"{len(rows)} receipt(s) added to Google Sheets successfully",
        "rows_added": len(rows),
        "sheet_url": get_sheet_url(sheet_id),
    }
