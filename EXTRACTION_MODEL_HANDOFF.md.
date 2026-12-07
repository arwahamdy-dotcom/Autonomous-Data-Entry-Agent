# Role 3 – Extraction Model Handoff

## Model
Qwen2.5-VL-3B-Instruct, fine-tuned using QLoRA.

## Extracted fields
- invoice_number
- date
- supplier
- total

## Training
- Training records: 1,959
- Epochs: 2
- Best validation loss: 0.02928
- LoRA rank: 16

## Evaluation
The project includes:
- Fine-tuned Qwen evaluation
- Zero-shot Qwen baseline
- Gemini 2.5 Flash comparison
- Separate 34-document Arabic/mixed evaluation

See model_results_report.md and real34_summary.md for results.

## Integration
The extraction output must be passed to the cleaning and validation stage before being stored in the final spreadsheet.

## Important limitations
- Predictions require validation and human review.
- The 34-document benchmark is separate from the 300-document comparison.
- Adapter weights are stored separately and are not committed to GitHub.
- A fresh-environment inference test and complete teammate integration test remain pending.
