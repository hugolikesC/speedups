# Text development runs

[Raw nanoseconds](native-text.json) · [Source of the inputs](../applications/text/) · [Measurement code](../develop.py)

Runtime native. Each job has 32,768 input items and 3,072 requests. The table shows median elapsed milliseconds over 5 new processes per cell. The last column divides the first method’s median by the smallest of the other medians. This comparison uses hindsight and counts every launch through exit.

| Job | 0 | 1 | 2 | 3 | 4 | 5 | Best alternative | Ratio |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | --- | ---: |
| [CI](../applications/text/CI/README.md) | 42.85 | 9.65 | 9.78 | 12.86 | 13.32 | 10.38 | 1 | 4.439× |
| [D](../applications/text/D/README.md) | 19.88 | 10.05 | 10.90 | 9.99 | 10.32 | 11.08 | 3 | 1.990× |
| [AA](../applications/text/AA/README.md) | 8.45 | 8.34 | 9.22 | 9.09 | 9.59 | 8.90 | 1 | 1.014× |
| [AS](../applications/text/AS/README.md) | 30.91 | 12.26 | 10.91 | 12.77 | 10.68 | 10.75 | 4 | 2.894× |
| [BJ](../applications/text/BJ/README.md) | 31.73 | 11.68 | 9.34 | 9.36 | 9.48 | 9.74 | 2 | 3.397× |
| [BT](../applications/text/BT/README.md) | 29.92 | 9.85 | 10.84 | 11.39 | 10.52 | 10.82 | 1 | 3.036× |
| Sum | 163.73 | 61.83 | 60.99 | 65.47 | 63.91 | 61.67 | 2 | 2.685× |

The final row compares sums of job medians and picks one fixed alternative across all six jobs. Each cell includes file reading, process startup, answer generation and output. The parent checked every byte. Each first call started without a persistent application cache. System caches could be warm.

These are development measurements on one Apple Silicon computer with other project work in progress. They are useful for choosing controls, with no claim about an unseen workload or a universal advantage.
