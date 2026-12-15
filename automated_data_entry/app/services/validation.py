
from app.schemas.receipt import ReceiptData


def validate_receipt(data: dict) -> dict:

    if not isinstance(data, dict):
        raise ValueError("Extracted data must be a dictionary")

    required_fields = [
        "invoice_number",
        "date",
        "supplier",
        "total"
    ]

    normalized_data = {
        field: (
            "" if data.get(field) is None
            else str(data.get(field, "")).strip()
        )
        for field in required_fields
    }

    receipt = ReceiptData(**normalized_data)

    return receipt.model_dump()
