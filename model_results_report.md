# Invoice Extraction Model Evaluation Report

## Objective
Compare Qwen2.5-VL-3B zero-shot, LoRA fine-tuned Qwen2.5-VL-3B, and Gemini 2.5 Flash on the same 300 invoice documents. The target fields are invoice number, date, supplier, and total.

## Evaluation setup
- Evaluation set: 300 documents, matched by `doc_id`.
- Ground truth: the `gt` field stored with the prediction records.
- Missing predictions and malformed outputs are counted as incorrect.
- Valid output coverage means a prediction was stored as a JSON object/dictionary.
- Text-normalized matching converts Arabic-Indic digits to Western digits and normalizes whitespace.
- Date-normalized matching additionally attempts to standardize common date formats to DD/MM/YYYY.

## Results

| Model | Valid outputs | Coverage | Invoice number | Date | Supplier | Total | All fields | All fields normalized |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Qwen Zero-shot | 298/300 | 99.33% | 22.67% | 44.33% | 22.33% | 39.33% | 4.00% | 5.67% |
| Fine-tuned Qwen | 285/300 | 95.00% | 80.67% | 23.00% | 88.33% | 87.00% | 16.67% | 36.67% |
| Gemini 2.5 Flash | 297/300 | 99.00% | 76.00% | 25.00% | 98.00% | 77.33% | 15.67% | 37.00% |

## Normalized field-level results

| Model | Invoice number | Date | Supplier | Total | All fields |
|---|---:|---:|---:|---:|---:|
| Qwen Zero-shot | 22.67% | 51.67% | 22.33% | 39.33% | 5.67% |
| Fine-tuned Qwen | 80.67% | 44.67% | 88.33% | 87.00% | 36.67% |
| Gemini 2.5 Flash | 76.00% | 52.33% | 98.00% | 77.33% | 37.00% |

## Interpretation
- Fine-tuning substantially improved Qwen over its zero-shot baseline, especially for invoice number, supplier, and total extraction.
- Fine-tuned Qwen achieved the strongest normalized invoice-number and total scores.
- Gemini achieved the strongest normalized date and supplier scores.
- On the all-fields normalized metric, Gemini scored 111/300 (37.00%) and fine-tuned Qwen scored 110/300 (36.67%). This is a one-document difference, so the two systems are effectively very close on this evaluation.
- Zero-shot Qwen scored 17/300 (5.67%) on normalized all-fields accuracy.

## Reliability and errors
- Fine-tuned Qwen produced 285 valid prediction objects; 15 records failed JSON extraction. The saved error log reports responses consisting of exclamation marks rather than a JSON object.
- Gemini produced 297 prediction records; 3 of the 300 document IDs had no Gemini prediction in the saved output.
- Qwen zero-shot predictions were present as dictionaries for 298 documents; 2 were missing or malformed.

## Recommendation
For a single model chosen strictly by normalized all-fields accuracy and output coverage on this 300-document set, Gemini has a very small lead. Fine-tuned Qwen is a strong alternative and is better on invoice number and total. If deployment constraints, local execution, data control, or API cost matter, fine-tuned Qwen may still be preferable. A field-level hybrid is a possible next experiment, but should be validated before adoption.

## Limitations
- The all-fields score is demanding: all four fields must be correct on the same invoice.
- The dataset contains 300 documents and should not be treated as proof of performance on all real-world invoice layouts.
- Prompting and inference configurations should be documented and aligned before making a strict model-to-model causal comparison.
- Date normalization covers only the listed common formats; other valid formats may be counted as mismatches.
- This report evaluates extraction outputs and formatting reliability; it does not assess the full downstream application or human-review workflow.
