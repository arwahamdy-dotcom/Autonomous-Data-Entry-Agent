# Qwen Invoice Extraction

This folder contains a reusable inference script for the fine-tuned Qwen2.5-VL-3B-Instruct invoice/receipt extraction adapter.

## What it extracts

The model returns these four fields:

- `invoice_number`
- `date`
- `supplier`
- `total`

The prompt asks the model to copy values as written and return `null` when a field is missing. Outputs are predictions and should be reviewed before being treated as verified data.

## Files

- `infer.py` — loads the base Qwen2.5-VL model and a PEFT adapter, processes one image or a folder of images, and writes JSONL predictions.

## Requirements

Run in a CUDA-enabled Python environment. Install compatible versions of:

```bash
pip install torch transformers peft bitsandbytes qwen-vl-utils pillow
```

The script requires a compatible NVIDIA GPU and CUDA setup. CPU-only inference is not supported by this 4-bit script.

## Adapter setup

The adapter is not included in this repository. Obtain the separately supplied adapter backup, extract it, and locate the `qwen_invoice_lora_best` directory. That directory must contain at least:

- `adapter_config.json`
- `adapter_model.safetensors`

The base model `Qwen/Qwen2.5-VL-3B-Instruct` is loaded from Hugging Face when the script runs, so internet access and any required Hugging Face access are needed on first use.

## Run

For one image:

```bash
python infer.py path/to/receipt.jpg --adapter path/to/qwen_invoice_lora_best --output predictions.jsonl
```

For a folder of images:

```bash
python infer.py path/to/receipt_images/ --adapter path/to/qwen_invoice_lora_best --output predictions.jsonl
```

The output is JSON Lines: one record per image, including the image filename, whether JSON parsing succeeded, the four extracted fields, and the raw model output. Records that fail parsing or inference are marked `parsed: false` and should be reviewed.

## Limitations

- The script performs extraction only; it does not perform the project's downstream cleaning, validation, human approval, or Google Sheets export.
- Model output is not guaranteed to be correct, even when JSON parsing succeeds.
- The adapter weights and receipt images are intentionally kept outside this Git repository. Do not commit model weights, API keys, private receipts, or other sensitive data.
- This inference script has not been independently validated in a fresh environment as part of this README. Test it with the project's adapter and a CUDA-enabled environment before integrating it into the application.
