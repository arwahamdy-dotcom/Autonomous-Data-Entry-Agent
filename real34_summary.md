### Fine-tuned, validation sample  (n=100, valid JSON 100.0%)

| field | accuracy | 95% CI |
|---|---|---|
| invoice_number | 84.0% | 76.0% - 91.0% |
| date | 87.0% | 80.0% - 93.0% |
| supplier | 95.0% | 90.0% - 99.0% |
| total | 91.0% | 85.0% - 96.0% |
| total_numeric | 91.0% | 85.0% - 96.0% |
| all_fields | 67.0% | 57.0% - 76.0% |

By seen_template:
```
                 n  invoice_number  date  supplier  total  total_numeric  all_fields
seen_template                                                                       
True           100            0.84  0.87      0.95   0.91           0.91        0.67
```

By language:
```
           n  invoice_number   date  supplier  total  total_numeric  all_fields
language                                                                       
ar        47           0.809  0.787     0.915  0.830          0.830       0.511
en        18           0.833  0.889     1.000  0.944          0.944       0.778
mixed     35           0.886  0.971     0.971  1.000          1.000       0.829
```

By quality:
```
          n  invoice_number   date  supplier  total  total_numeric  all_fields
quality                                                                       
blurry   19           0.737  0.895     1.000  0.895          0.895       0.579
clear    36           0.833  0.917     0.917  0.889          0.889       0.694
noisy    22           0.909  0.864     0.909  0.955          0.955       0.682
tilted   23           0.870  0.783     1.000  0.913          0.913       0.696
```

### Fine-tuned, TEST (synthetic)  (n=1154, valid JSON 100.0%)

| field | accuracy | 95% CI |
|---|---|---|
| invoice_number | 58.9% | 56.2% - 61.7% |
| date | 69.0% | 66.3% - 71.7% |
| supplier | 60.2% | 57.4% - 62.9% |
| total | 76.3% | 73.8% - 78.8% |
| total_numeric | 76.7% | 74.3% - 79.1% |
| all_fields | 38.1% | 35.4% - 40.8% |

By seen_template:
```
                  n  invoice_number   date  supplier  total  total_numeric  all_fields
seen_template                                                                         
False          1035           0.572  0.669     0.558  0.749          0.753       0.350
True            119           0.739  0.874     0.983  0.891          0.891       0.655
```

By language:
```
            n  invoice_number   date  supplier  total  total_numeric  all_fields
language                                                                        
ar        708           0.438  0.516     0.357  0.647          0.650       0.141
en         17           0.765  1.000     1.000  0.941          0.941       0.765
mixed     429           0.832  0.965     0.991  0.949          0.953       0.762
```

By quality:
```
           n  invoice_number   date  supplier  total  total_numeric  all_fields
quality                                                                        
blurry   222           0.541  0.703     0.811  0.779          0.784       0.405
clear    465           0.641  0.688     0.471  0.806          0.811       0.374
noisy    243           0.613  0.741     0.667  0.770          0.774       0.449
tilted   224           0.504  0.625     0.598  0.652          0.652       0.299
```

### ZERO-SHOT baseline, same 300 test images  (n=300, valid JSON 99.3%)

| field | accuracy | 95% CI |
|---|---|---|
| invoice_number | 22.7% | 18.0% - 27.3% |
| date | 58.0% | 52.3% - 63.7% |
| supplier | 22.7% | 18.0% - 27.3% |
| total | 39.3% | 34.0% - 44.7% |
| total_numeric | 44.7% | 39.3% - 50.3% |
| all_fields | 5.7% | 3.3% - 8.3% |

By seen_template:
```
                 n  invoice_number   date  supplier  total  total_numeric  all_fields
seen_template                                                                        
False          269           0.212  0.565     0.190  0.383          0.439       0.045
True            31           0.355  0.710     0.548  0.484          0.516       0.161
```

By language:
```
            n  invoice_number   date  supplier  total  total_numeric  all_fields
language                                                                        
ar        189           0.048  0.386     0.153  0.286          0.333       0.005
en          5           0.600  1.000     0.800  0.800          0.800       0.400
mixed     106           0.528  0.906     0.330  0.566          0.632       0.132
```

By quality:
```
           n  invoice_number   date  supplier  total  total_numeric  all_fields
quality                                                                        
blurry    57           0.123  0.579     0.316  0.421          0.509       0.035
clear    128           0.266  0.578     0.141  0.414          0.445       0.055
noisy     56           0.268  0.643     0.357  0.393          0.464       0.089
tilted    59           0.203  0.525     0.203  0.322          0.373       0.051
```

### Training config
```
{
  "EPOCHS": 2,
  "ACC": 8,
  "LR": 0.0002,
  "step": 490,
  "seen": 3918,
  "skipped": 0,
  "best": 0.02928242360924287,
  "model": "Qwen2.5-VL-3B-Instruct 4-bit NF4 + LoRA r16",
  "max_pixels": "320*28*28",
  "dates": "targets normalised to DD/MM/YYYY (year-last numeric dates assumed day-first)",
  "eval_note": "CORD val/test excluded (Indonesian, only total labelled)"
}
```
