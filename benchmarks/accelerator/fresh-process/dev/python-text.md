# Text development runs

[Raw nanoseconds](python-text.json) · [Source of the inputs](../applications/text/) · [Measurement code](../develop.py)

Runtime 3.13.18. Each job has 12,288 input items and 1,200 requests. The table shows median elapsed milliseconds over 3 new processes per cell. The last column divides the first method’s median by the smallest of the other medians. This comparison uses hindsight and counts every launch through exit.

| Job | direct | G | AE | AY | BO | BU | CJ | Best alternative | Ratio |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- | ---: |
| [CI](../applications/text/CI/README.md) | 56.44 | 41.63 | 40.17 | 43.37 | 43.47 | 41.12 | 42.93 | AE | 1.405× |
| [D](../applications/text/D/README.md) | 39.31 | 43.27 | 43.60 | 47.72 | 45.11 | 45.33 | 49.16 | G | 0.909× |
| [AA](../applications/text/AA/README.md) | 37.13 | 39.33 | 39.42 | 36.87 | 38.47 | 39.20 | 41.73 | AY | 1.007× |
| [AS](../applications/text/AS/README.md) | 106.09 | 62.87 | 40.57 | 52.75 | 57.21 | 49.24 | 44.25 | AE | 2.615× |
| [BJ](../applications/text/BJ/README.md) | 45.63 | 42.50 | 40.07 | 43.49 | 47.13 | 43.40 | 42.54 | AE | 1.139× |
| [BT](../applications/text/BT/README.md) | 46.79 | 35.14 | 38.97 | 39.46 | 39.96 | 37.12 | 39.37 | G | 1.332× |
| Sum | 331.40 | 264.73 | 242.80 | 263.66 | 271.34 | 255.41 | 259.99 | AE | 1.365× |

The final row compares sums of job medians and picks one fixed alternative across all six jobs. Each cell includes file reading, process startup, answer generation and output. The parent checked every byte. Each first call started without a persistent application cache. System caches could be warm.

These are development measurements on one Apple Silicon computer with other project work in progress. They are useful for choosing controls, with no claim about an unseen workload or a universal advantage.
