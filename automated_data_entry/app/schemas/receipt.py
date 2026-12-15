from typing import Optional
from pydantic import BaseModel, ConfigDict


class ReceiptData(BaseModel):
    model_config = ConfigDict(extra="ignore")

    invoice_number: str
    date: str
    supplier: str
    total: str


class ExportFields(BaseModel):
    model_config = ConfigDict(extra="ignore")

    invoice_number: Optional[str] = None
    date: Optional[str] = None
    supplier: Optional[str] = None
    total: Optional[str] = None


class ExportRecord(BaseModel):
    model_config = ConfigDict(extra="ignore")

    file: Optional[str] = ""
    fields: ExportFields


class ExportRequest(BaseModel):
    records: list[ExportRecord]
