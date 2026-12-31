# Rect development runs

[Raw nanoseconds](native-rect.json) · [Source of the inputs](../applications/rect/) · [Measurement code](../develop.py)

Runtime native. Each job has 32,768 input items and 3,072 requests. The table shows median elapsed milliseconds over 5 new processes per cell. The last column divides the first method’s median by the smallest of the other medians. This comparison uses hindsight and counts every launch through exit.

| Job | 0 | 1 | 2 | 3 | 4 | 5 | Best alternative | Ratio |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | --- | ---: |
| [CR](../applications/rect/CR/README.md) | 76.99 | 14.06 | 13.81 | 16.27 | 12.20 | 14.09 | 4 | 6.310× |
| [V](../applications/rect/V/README.md) | 8.97 | 9.56 | 8.60 | 8.60 | 8.86 | 9.55 | 3 | 1.043× |
| [AN](../applications/rect/AN/README.md) | 9.60 | 9.79 | 9.70 | 10.19 | 10.94 | 9.19 | 5 | 1.045× |
| [BH](../applications/rect/BH/README.md) | 14.23 | 10.12 | 9.52 | 9.47 | 10.58 | 10.73 | 3 | 1.503× |
| [BQ](../applications/rect/BQ/README.md) | 21.64 | 10.29 | 9.08 | 10.19 | 9.81 | 12.30 | 2 | 2.384× |
| [BY](../applications/rect/BY/README.md) | 26.52 | 10.62 | 10.54 | 10.63 | 11.58 | 8.28 | 5 | 3.202× |
| Sum | 157.95 | 64.44 | 61.25 | 65.36 | 63.97 | 64.13 | 2 | 2.579× |

The final row compares sums of job medians and picks one fixed alternative across all six jobs. Each cell includes file reading, process startup, answer generation and output. The parent checked every byte. Each first call started without a persistent application cache. System caches could be warm.

These are development measurements on one Apple Silicon computer with other project work in progress. They are useful for choosing controls, with no claim about an unseen workload or a universal advantage.
