# Qwen Invoice Extraction

This repository contains the inference script for the fine-tuned **Qwen2.5-VL-3B-Instruct** invoice and receipt extraction model.

The image-extraction component is intended to process invoice/receipt images in **English, Arabic, and mixed Arabic-English content**. It extracts four fields and returns structured JSON predictions. The adapter weights are stored separately and are not committed to this repository.

## Extracted fields

- `invoice_number`
- `date`
- `supplier`
- `total`

The extraction prompt asks the model to preserve the original language and script for the invoice number, supplier, and total. Dates are requested in `DD/MM/YYYY` format using Western digits. Missing fields should be returned as `null`.

These are model predictions. A successfully parsed JSON response does not guarantee that the extracted values are correct; downstream validation and review are required.

## Repository files

- `infer.py` — loads the base model and PEFT adapter, processes one image or a folder of images, and writes one JSONL record per image.
- `EXTRACTION_MODEL_HANDOFF.md` — model setup, inference instructions, validation results, and integration handoff.

## Model and adapter

- Base model: `Qwen/Qwen2.5-VL-3B-Instruct`
- Fine-tuning: QLoRA / PEFT adapter
- Quantization at inference: 4-bit NF4 with double quantization
- Image pixel limits: `128 * 28 * 28` minimum and `640 * 28 * 28` maximum

The adapter is not included in this GitHub repository. Obtain the separately shared adapter backup and point `--adapter` to the extracted `qwen_invoice_lora_best` directory. It must contain:

- `adapter_config.json`
- `adapter_model.safetensors`

The base model and processor are downloaded from Hugging Face when first loaded, so the environment needs internet access. Hugging Face authentication is only needed if access to the selected model or environment requires it.

## Requirements

Run inference in a CUDA-enabled Python environment with a compatible NVIDIA GPU and CUDA setup. The 4-bit inference script does not support CPU-only execution.

Install the required packages:

```bash
pip install torch transformers peft bitsandbytes qwen-vl-utils pillow
```

The inference workflow was successfully tested in a fresh Kaggle runtime with a Tesla T4 GPU. The tested environment included PyTorch 2.11.0+cu130, Transformers 5.20.2, PEFT 0.21.2, and bitsandbytes installed at version 0.46.1 or later. Other environments should use compatible package versions and a supported CUDA/bitsandbytes setup.

## Run inference

For one image:

```bash
python infer.py path/to/invoice.jpg --adapter path/to/qwen_invoice_lora_best --output predictions.jsonl
```

For a folder of images:

```bash
python infer.py path/to/invoice_images/ --adapter path/to/qwen_invoice_lora_best --output predictions.jsonl
```

Supported image extensions are JPG, JPEG, PNG, WEBP, BMP, TIF, and TIFF. The script processes image files directly inside the specified folder (not recursively through nested folders).

### Output format

The output is JSON Lines (JSONL), with one record per image. A successful parse has this structure:

```json
{
  "image": "invoice_001.jpg",
  "parsed": true,
  "fields": {
    "invoice_number": "INV-001",
    "date": "10/01/2022",
    "supplier": "Example Supplier",
    "total": "1500"
  },
  "raw_output": "{...}"
}
```

The values above are illustrative only. Actual values depend on the input image.

- `parsed: true` means the model response contained JSON that could be parsed. It does **not** mean the extracted values are verified.
- `parsed: false` means the response could not be parsed or inference failed. Check the `error` or `raw_output` field and review the record.
- Missing fields are represented as `null` in the `fields` object.

## Validation snapshot

A balanced **20-image spot validation** was run on the held-out test data: 10 Arabic/mixed invoices and 10 English invoices. The predictions were compared against the corresponding labelled fields. Two English date comparisons were initially counted incorrectly because the comparison script did not recognize English month-name ground-truth dates; after correcting those comparisons, the results were:

| Field | Arabic/mixed | English |
|---|---:|---:|
| Invoice number | 7/10 (70%) | 9/10 (90%) |
| Date | 9/10 (90%) | 10/10 (100%) |
| Supplier | 8/10 (80%) | 10/10 (100%) |
| Total | 10/10 (100%) | 10/10 (100%) |
| **Overall field accuracy** | **34/40 (85%)** | **39/40 (97.5%)** |

**Combined result: 73/80 fields correct (91.25%).**

All 20 model responses produced parseable JSON, with zero records flagged for parsing/inference review by the script. This is separate from field-level accuracy: some parsed values were still incorrect.

This is a small spot-validation sample, not a comprehensive benchmark or a guarantee of real-world performance. The main observed errors were in Arabic invoice-number digits and Arabic supplier names, with one Arabic date-year error and one English invoice-number digit error. All totals matched in this sample. Use human review and application-level validation before relying on extracted values.

## Integration boundary

This component handles **image-to-structured-field extraction**. It does not implement:

- JSON-file parsing or validation
- The project's cleaning and validation stage
- Google Sheets creation or export
- Frontend upload handling or the final spreadsheet-link response

For the project application, the backend should route invoice images to this model and route uploaded JSON files through ordinary Python JSON parsing/validation. Both routes can then pass structured records to the shared cleaning/validation and spreadsheet-export stages.

For a long-running backend, load the base model and adapter once when the model service starts and reuse the loaded model and processor for incoming image requests. Do not reload the 3B model for every uploaded invoice. The included `infer.py` is a command-line inference script; the backend team may wrap its model-loading and extraction functions in the application's API/service layer.

## Limitations and handling

- Model predictions require validation and human review, especially for visually similar digits and Arabic supplier names.
- JSON parsing success is not the same as extraction correctness.
- The adapter weights and invoice images are intentionally kept outside this Git repository. Do not commit model weights, API keys, private invoices, or other sensitive data.
- Kaggle was used for validation; it is a testing environment, not a permanent production hosting solution. The deployed backend needs an appropriate GPU environment for this 4-bit inference setup.
