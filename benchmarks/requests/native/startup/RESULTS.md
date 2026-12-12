# A supplier basket in a fresh Python process

Each [trial](PLAN.md) measures process launch, imports, input construction, the ordered updates, complete output and exit. The native worker receives a fresh copy of the same prebuilt file on each launch. Staging and compilation are excluded. Operating system caches can be warm. This experiment does not time a stable prebuilt path or an engine already open in a long-lived process.

All methods write the same seven answers per frame. Plain recomputes the basket. Checked and Trusted are the Python package modes. Native loads the checked C engine using the explicit package helper. Values are medians in ms over eight balanced rounds after one warmup. Ratios above one favor Native. Wins compare each matched round, including the worker's entire lifetime.

| CPython | Frames | Bytes | Plain | Checked | Trusted | Native | Checked / Native | Trusted / Native | Wins vs Checked | Wins vs Plain |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| [3.13.18](py313.json) | 2 | 98 | 34.256 | 37.968 | 39.127 | 75.784 | 0.501× | 0.516× | 0/8 | 0/8 |
| [3.13.18](py313.json) | 16 | 792 | 35.790 | 38.441 | 40.053 | 75.044 | 0.512× | 0.534× | 0/8 | 0/8 |
| [3.13.18](py313.json) | 256 | 12,714 | 42.050 | 43.086 | 44.584 | 78.218 | 0.551× | 0.570× | 0/8 | 0/8 |
| [3.13.18](py313.json) | 4,096 | 203,454 | 90.677 | 84.806 | 62.253 | 79.686 | 1.064× | 0.781× | 6/8 | 7/8 |
| [3.15.3](py315.json) | 2 | 98 | 26.275 | 28.756 | 27.913 | 64.700 | 0.444× | 0.431× | 0/8 | 0/8 |
| [3.15.3](py315.json) | 16 | 792 | 24.870 | 29.843 | 29.683 | 63.705 | 0.468× | 0.466× | 0/8 | 0/8 |
| [3.15.3](py315.json) | 256 | 12,714 | 27.800 | 31.121 | 29.804 | 63.376 | 0.491× | 0.470× | 0/8 | 1/8 |
| [3.15.3](py315.json) | 4,096 | 203,454 | 85.546 | 88.000 | 72.180 | 79.075 | 1.113× | 0.913× | 7/8 | 6/8 |

Reproduce with the [driver](README.md). The [in-process comparison](../RESULTS.md) covers different programs. Treat these as two separate questions.
