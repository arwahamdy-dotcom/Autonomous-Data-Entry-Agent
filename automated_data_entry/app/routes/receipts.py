
from fastapi import APIRouter, UploadFile, File, HTTPException
from starlette.concurrency import run_in_threadpool

from app.services.extraction import extract_both
from app.services.merge_results import merge_receipt_results
from app.services.validation import validate_receipt
from app.services.google_sheets import append_receipt

router = APIRouter()


@router.post("/upload")
async def upload_receipt(file: UploadFile = File(...)):

    if not file.content_type or not file.content_type.startswith("image/"):
        raise HTTPException(
            status_code=400,
            detail="Please upload an image file."
        )

    image_bytes = await file.read()

    if not image_bytes:
        raise HTTPException(
            status_code=400,
            detail="Uploaded image is empty."
        )

    try:
        # Step 1: Send the same image to both models
        extraction_results = await run_in_threadpool(
            extract_both,
            image_bytes,
            file.filename or "invoice.jpg"
        )

        # Step 2: Merge Qwen2.5 and Qwen3 results
        merged_result = merge_receipt_results(
            extraction_results["full_result"],
            extraction_results["date_result"]
        )

        # Step 3: Validate the merged data
        validated_data = validate_receipt(merged_result)

        # Step 4: Append data to Google Sheets
        sheets_result = await run_in_threadpool(
            append_receipt,
            validated_data
        )

        return {
            "success": True,
            "message": "Invoice processed successfully",
            "data": validated_data,
            "google_sheets": sheets_result
        }

    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Invoice processing failed: {str(e)}"
        )
