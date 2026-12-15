import json
from pathlib import Path
from fastapi import APIRouter, UploadFile, File
from fastapi.responses import JSONResponse
from starlette.concurrency import run_in_threadpool

from app.schemas.receipt import ExportRequest
from app.services.extraction import extract_both
from app.services.merge_results import merge_receipt_results
from app.services.google_sheets import append_receipts

router = APIRouter()

FIELDS = ("invoice_number", "date", "supplier", "total")
IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp", ".bmp", ".tif", ".tiff"}
MAX_FILE_BYTES = 10 * 1024 * 1024  # 10 MB (matches frontend CONFIG.MAX_FILE_MB)


def _error(status_code: int, message: str) -> JSONResponse:
    return JSONResponse(
        status_code=status_code,
        content={"ok": False, "error": message},
    )


def _normalize_nullable_fields(raw: dict) -> dict:
    result = {}
    for field in FIELDS:
        val = raw.get(field)
        if val is None:
            result[field] = None
        else:
            text = str(val).strip()
            result[field] = text if text else None
    return result


def _parse_json_upload(content: bytes, filename: str) -> list[dict]:
    try:
        payload = json.loads(content.decode("utf-8-sig"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise ValueError(f"Invalid JSON file: {exc}") from exc

    if isinstance(payload, dict) and isinstance(payload.get("records"), list):
        items = payload["records"]
    elif isinstance(payload, list):
        items = payload
    elif isinstance(payload, dict):
        items = [payload]
    else:
        raise ValueError("JSON must be an object, a list of objects, or {\"records\": [...]}")

    if not items:
        raise ValueError("JSON file contains no records")

    records = []
    for idx, item in enumerate(items, start=1):
        if not isinstance(item, dict):
            continue
        raw_fields = item.get("fields") if isinstance(item.get("fields"), dict) else item
        rec_name = item.get("file") or (filename if len(items) == 1 else f"{filename} #{idx}")
        fields = _normalize_nullable_fields(raw_fields)
        records.append({
            "file": str(rec_name),
            "parsed": any(v is not None for v in fields.values()),
            "fields": fields,
        })

    if not records:
        raise ValueError("No valid invoice objects found in JSON file")

    return records


@router.post("/extract")
async def extract_invoice(file: UploadFile = File(...)):
    filename = file.filename or "invoice.jpg"
    ext = Path(filename).suffix.lower()
    content_type = (file.content_type or "").lower()

    data = await file.read()
    if not data:
        return _error(400, "Uploaded file is empty.")
    if len(data) > MAX_FILE_BYTES:
        return _error(413, "File exceeds the 10MB limit.")

    # Handle JSON invoice file
    if ext == ".json" or content_type == "application/json":
        try:
            records = _parse_json_upload(data, filename)
            return {"ok": True, "records": records}
        except ValueError as exc:
            return _error(400, str(exc))

    # Handle image file
    if ext not in IMAGE_EXTENSIONS and not content_type.startswith("image/"):
        return _error(400, "Unsupported file type. Upload an invoice image or JSON file.")

    try:
        extraction_results = await run_in_threadpool(extract_both, data, filename)
        merged = merge_receipt_results(
            extraction_results["full_result"],
            extraction_results["date_result"],
        )
        fields = _normalize_nullable_fields(merged)
        return {
            "ok": True,
            "records": [
                {
                    "file": filename,
                    "parsed": any(v is not None for v in fields.values()),
                    "fields": fields,
                }
            ],
        }
    except ValueError:
        # Model responded, but output could not be parsed cleanly -> allow manual entry in UI
        return {
            "ok": True,
            "records": [
                {
                    "file": filename,
                    "parsed": False,
                    "fields": {field: None for field in FIELDS},
                }
            ],
        }
    except ConnectionError as exc:
        return _error(502, str(exc))
    except Exception as exc:
        return _error(500, f"Extraction failed: {exc}")


@router.post("/export")
async def export_invoices(payload: ExportRequest):
    if not payload.records:
        return _error(400, "No records provided to export.")

    rows = [record.fields.model_dump() for record in payload.records]

    try:
        result = await run_in_threadpool(append_receipts, rows)
        return {
            "ok": True,
            "sheet_url": result["sheet_url"],
            "rows_added": result["rows_added"],
        }
    except Exception as exc:
        return _error(500, f"Failed to export to Google Sheets: {exc}")
