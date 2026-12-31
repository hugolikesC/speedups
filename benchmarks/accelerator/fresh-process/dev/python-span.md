# Span development runs

[Raw nanoseconds](python-span.json) · [Source of the inputs](../applications/span/) · [Measurement code](../develop.py)

Runtime 3.13.18. Each job has 12,288 input items and 1,200 requests. The table shows median elapsed milliseconds over 3 new processes per cell. The last column divides the first method’s median by the smallest of the other medians. This comparison uses hindsight and counts every launch through exit.

| Job | direct | V | AN | BH | BQ | BY | CR | Best alternative | Ratio |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- | ---: |
| [CO](../applications/span/CO/README.md) | 170.90 | 42.59 | 46.96 | 43.57 | 48.82 | 47.18 | 41.40 | CR | 4.128× |
| [R](../applications/span/R/README.md) | 41.39 | 42.56 | 41.48 | 43.18 | 40.81 | 40.39 | 40.61 | BY | 1.025× |
| [AM](../applications/span/AM/README.md) | 41.76 | 39.42 | 45.12 | 41.60 | 42.28 | 40.37 | 39.81 | V | 1.059× |
| [BD](../applications/span/BD/README.md) | 64.91 | 44.10 | 43.29 | 40.05 | 46.83 | 43.66 | 39.52 | CR | 1.642× |
| [BP](../applications/span/BP/README.md) | 88.26 | 38.29 | 41.48 | 43.36 | 42.95 | 52.89 | 38.59 | V | 2.305× |
| [BW](../applications/span/BW/README.md) | 40.10 | 36.19 | 38.95 | 38.99 | 38.28 | 40.68 | 37.44 | V | 1.108× |
| Sum | 447.32 | 243.16 | 257.28 | 250.75 | 259.97 | 265.16 | 237.38 | CR | 1.884× |

The final row compares sums of job medians and picks one fixed alternative across all six jobs. Each cell includes file reading, process startup, answer generation and output. The parent checked every byte. Each first call started without a persistent application cache. System caches could be warm.

These are development measurements on one Apple Silicon computer with other project work in progress. They are useful for choosing controls, with no claim about an unseen workload or a universal advantage.
