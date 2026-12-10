# Role 3 – Extraction Model Handoff

## 1. Component overview

The image-extraction component uses the fine-tuned **Qwen/Qwen2.5-VL-3B-Instruct** model with a QLoRA/PEFT adapter.

It accepts invoice/receipt images containing English, Arabic, or mixed Arabic-English content and predicts these four fields:

- `invoice_number`
- `date`
- `supplier`
- `total`

This handoff covers the model, adapter, inference script, validation snapshot, and the information the backend team needs to integrate image extraction.

## 2. Model and training configuration

- Base model: `Qwen/Qwen2.5-VL-3B-Instruct`
- Fine-tuning method: QLoRA / PEFT
- Training records: 1,959
- Epochs: 2
- Best validation loss: 0.02928
- LoRA rank: 16
- Inference quantization: 4-bit NF4 with double quantization
- Image pixel limits: `128 * 28 * 28` minimum and `640 * 28 * 28` maximum

The extraction prompt requests JSON only, preserves the original language and script for invoice number, supplier, and total, requests dates in `DD/MM/YYYY` with Western digits, and uses `null` for missing fields.

## 3. Repository and adapter files

The GitHub repository is:

`https://github.com/arwahamdy-dotcom/Autonomous-Data-Entry-Agent`

Relevant repository file:

- `infer.py` — command-line inference script.

The adapter weights are stored separately and are **not** committed to GitHub. The tested adapter backup is available in the separately shared Kaggle dataset at:

`/kaggle/input/datasets/arwahamdy222/adapters-backup1/qwen_invoice_lora_best`

The adapter directory must contain:

- `adapter_config.json`
- `adapter_model.safetensors`

Obtain the adapter backup and make the directory available to the backend environment. Do not commit the adapter weights or private invoice images to the repository.

## 4. Environment requirements

Inference requires:

- A compatible NVIDIA GPU with CUDA
- PyTorch
- Transformers
- PEFT
- bitsandbytes
- qwen-vl-utils
- Pillow

Install the dependencies in the target environment:

```bash
pip install torch transformers peft bitsandbytes qwen-vl-utils pillow
```

The fresh-runtime validation was completed on a Kaggle Tesla T4 using PyTorch 2.11.0+cu130, Transformers 5.20.2, PEFT 0.21.2, and bitsandbytes 0.46.1 or later. The base model and processor are downloaded from Hugging Face when loaded, so the environment needs internet access on first use.

The script uses 4-bit GPU inference. CPU-only inference is not supported by this implementation.

## 5. Running the inference script

Single image:

```bash
python infer.py path/to/invoice.jpg \
  --adapter path/to/qwen_invoice_lora_best \
  --output predictions.jsonl
```

Folder of images:

```bash
python infer.py path/to/invoice_images/ \
  --adapter path/to/qwen_invoice_lora_best \
  --output predictions.jsonl
```

The script loads the model and adapter, processes the image file(s), and writes one JSONL record per image. It supports JPG, JPEG, PNG, WEBP, BMP, TIF, and TIFF files directly inside the input folder.

### Output structure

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

The example values are illustrative. The actual output contains the model's prediction.

- `parsed: true` means the response was valid JSON and the four expected keys were extracted.
- `parsed: false` means parsing or inference failed; inspect the `error` or `raw_output` field.
- A parseable response can still contain incorrect values. The `parsed` flag is not a correctness score.

## 6. Validation results

### Fresh-environment inference check

The inference script was run in a fresh Kaggle runtime with the separately stored adapter. The model and adapter loaded successfully, and all 20 images in the balanced spot-validation run produced parseable JSON:

- Images processed: 20
- Parseable predictions: 20
- Records flagged for parsing/inference review: 0

### Balanced 20-image field comparison

A balanced sample of 20 labelled test images was used: 10 Arabic/mixed and 10 English. Field predictions were compared with their ground-truth values.

| Field | Arabic/mixed | English |
|---|---:|---:|
| Invoice number | 7/10 (70%) | 9/10 (90%) |
| Date | 9/10 (90%) | 10/10 (100%) |
| Supplier | 8/10 (80%) | 10/10 (100%) |
| Total | 10/10 (100%) | 10/10 (100%) |
| **Overall** | **34/40 (85%)** | **39/40 (97.5%)** |

**Combined field accuracy: 73/80 (91.25%).**

Two English dates were initially marked incorrect by the comparison script because the ground-truth values used English month names while the predictions used the requested numeric date format. After correcting the date comparison, both were counted as matches.

The main errors in this sample were:
- Arabic invoice-number digit recognition
- Arabic supplier-name recognition
- One Arabic date-year mismatch
- One English invoice-number digit mismatch

All 20 totals matched in this sample.

**Interpretation:** these results show that the model can produce useful structured extractions in both language groups, with stronger results on this small English sample. Arabic/mixed extraction is functional but still needs particular review for invoice numbers, dates, and supplier names. This 20-image check is a small spot validation, not a comprehensive benchmark and should not be presented as a full-dataset or real-world accuracy guarantee.

Other project evaluation materials, including the separate 34-document Arabic/mixed evaluation and the broader model-comparison reports, are separate evaluation sets/reports and should not be conflated with this 20-image spot check.

## 7. Backend integration instructions

The application has two input routes:

1. **Invoice/receipt images:** send image files to the Qwen extraction component and receive the four predicted fields.
2. **JSON files:** parse and validate the uploaded JSON using Python's built-in `json` module. This route does not need the Qwen model.

Both routes should produce structured records for the shared cleaning/validation stage. The validated records can then be passed to the Google Sheets export component.

For the image route:

- Load the base model, processor, and adapter once when the backend model service starts.
- Reuse the loaded model and processor for incoming image requests; do not reload the 3B model for each invoice.
- Wrap the loading and extraction logic from `infer.py` in the backend service/API as needed. The current script is a command-line tool and writes JSONL output; it is not itself a FastAPI endpoint.
- Keep adapter files and any credentials outside the public repository.
- Return extraction results to the cleaning/validation stage. Do not treat model output as verified invoice data.

The model component does not implement frontend uploads, JSON parsing, cleaning/validation, Google Sheets API calls, or the final spreadsheet URL response. Those remain part of the other application components.

## 8. Known limitations and operational notes

- Visually similar digits can be confused, particularly in Arabic invoice numbers.
- Arabic supplier names may be misread or replaced with similar-looking words.
- A valid JSON response can contain incorrect field values.
- Missing values may be returned as `null`; downstream logic should handle them.
- Human review and validation are required before extracted values are treated as final.
- Kaggle was used for testing and validation, not as the permanent production host. Deployment requires a suitable GPU-backed environment for this 4-bit inference implementation.
- The adapter weights and source invoice images are stored separately from GitHub.

## 9. Handoff status

The model inference script is available in the repository, the adapter backup is stored separately, and fresh-runtime inference plus the balanced 20-image spot validation have been completed.

The backend team can begin integrating the image-extraction route using the instructions above. The remaining work for the application is the service/API integration and the other pipeline components; those are outside this model handoff.

---

## Qwen3-VL-8B Fine-Tuned Model

### Model Details
- **Base model:** `Qwen/Qwen3-VL-8B-Instruct`
- **Fine-tuning method:** LoRA
- **LoRA rank:** 8
- **LoRA alpha:** 16
- **Training duration:** 2 epochs
- **Optimizer steps:** 490
- **Training examples processed:** 3,918
- **Skipped examples:** 0
- **Best validation loss:** 0.024496

### Evaluation Results

Evaluated on a 300-document test set.

| Metric | Result |
|---|---:|
| Invoice number exact accuracy | 60.67% |
| Date exact accuracy | 74.33% |
| Supplier exact accuracy | 67.00% |
| Total exact accuracy | 75.00% |
| All-fields exact accuracy | 40.33% |
| All-fields fuzzy accuracy (similarity ≥90) | 51.00% |
| Mean field fuzzy similarity | 93.74% |
| Mean character error rate | 7.85% |
| Successfully parsed outputs | 100% |

### Evaluation Notes
- Exact accuracy requires the extracted value to match the reference exactly.
- Fuzzy similarity measures how closely the extracted value matches the reference.
- A successfully parsed output does not necessarily mean all extracted fields are correct.
- These results represent evaluation on the 300-document test set and should not be treated as a guarantee of production performance.

### Adapter Availability
The fine-tuned adapter was shared separately with the development team as a ZIP file. The adapter weights are not stored in this GitHub repository.

### Integration Notes
- The backend team should use the separately shared Qwen3 adapter with its corresponding base model.
- The repository does not currently contain a validated Qwen3 inference script.
- Confirm GPU memory availability and inference performance before deployment, as Qwen3-VL-8B is larger than the Qwen2.5-VL-3B model.
