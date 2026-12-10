# Batch results: decision vs truth

Combined from the five final runs' decision.json (the college batch stopped after 2E; 3E and 4E were run individually).

| File | True level | Methods | P(unbalanced) | Severity | Action | Run folder |
|---|---|---|---|---|---|---|
| 0E.csv | 0 (none) | 1:fft, 2:fft, 3:fft | 0.0 | none | NORMAL | 0E_2026-12-09_09-35-46 |
| 1E.csv | 1 (slight) | 1:fft, 2:fft, 3:fft | 0.021479713603818614 | slight | NORMAL | 1E_2026-12-09_09-41-57 |
| 2E.csv | 2 (moderate) | 1:fft, 2:fft, 3:fft | 0.9269461077844311 | moderate | WATCH | 2E_2026-12-09_22-15-12 |
| 3E.csv | 3 (high) | 1:fft, 2:fft, 3:fft | 1.0 | high | CRITICAL | 3E_2026-12-09_22-23-11 |
| 4E.csv | 4 (severe) | 1:fft, 2:fft, 3:fft | 1.0 | severe | CRITICAL | 4E_2026-12-09_22-27-37 |
