# Rect development runs

[Raw nanoseconds](python-rect.json) · [Source of the inputs](../applications/rect/) · [Measurement code](../develop.py)

Runtime 3.13.18. Each job has 12,288 input items and 1,200 requests. The table shows median elapsed milliseconds over 3 new processes per cell. The last column divides the first method’s median by the smallest of the other medians. This comparison uses hindsight and counts every launch through exit.

| Job | direct | D | AA | AS | BJ | BT | CI | Best alternative | Ratio |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- | ---: |
| [CR](../applications/rect/CR/README.md) | 636.79 | 58.54 | 57.45 | 64.94 | 63.62 | 60.65 | 58.05 | AA | 11.085× |
| [V](../applications/rect/V/README.md) | 40.81 | 38.89 | 43.63 | 41.76 | 36.97 | 40.13 | 42.49 | BJ | 1.104× |
| [AN](../applications/rect/AN/README.md) | 41.35 | 44.56 | 50.09 | 43.93 | 53.29 | 45.81 | 48.63 | AS | 0.941× |
| [BH](../applications/rect/BH/README.md) | 75.30 | 54.92 | 48.81 | 44.46 | 52.01 | 47.28 | 45.12 | AS | 1.694× |
| [BQ](../applications/rect/BQ/README.md) | 105.57 | 56.06 | 48.70 | 46.75 | 54.18 | 53.14 | 49.68 | AS | 2.258× |
| [BY](../applications/rect/BY/README.md) | 181.22 | 44.83 | 42.86 | 46.40 | 50.53 | 58.87 | 43.73 | AA | 4.228× |
| Sum | 1081.04 | 297.80 | 291.53 | 288.25 | 310.60 | 305.88 | 287.70 | CI | 3.757× |

The final row compares sums of job medians and picks one fixed alternative across all six jobs. Each cell includes file reading, process startup, answer generation and output. The parent checked every byte. Each first call started without a persistent application cache. System caches could be warm.

These are development measurements on one Apple Silicon computer with other project work in progress. They are useful for choosing controls, with no claim about an unseen workload or a universal advantage.
