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
