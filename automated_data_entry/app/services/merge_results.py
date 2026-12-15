
def merge_receipt_results(
    full_result: dict,
    date_result: dict
) -> dict:

    if not isinstance(full_result, dict):
        raise ValueError("Qwen2.5 result must be a JSON object")

    if not isinstance(date_result, dict):
        raise ValueError("Qwen3 result must be a JSON object")

    if "date" not in date_result:
        raise ValueError("Qwen3 did not return a date field")

    merged_result = full_result.copy()

    # Always take the date from Qwen3
    merged_result["date"] = date_result["date"]

    return merged_result
