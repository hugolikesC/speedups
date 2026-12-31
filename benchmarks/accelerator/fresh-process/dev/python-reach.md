# Reach development runs

[Raw nanoseconds](python-reach.json) · [Source of the inputs](../applications/reach/) · [Measurement code](../develop.py)

Runtime 3.13.18. Each job has 3,072 input items and 1,200 requests. The table shows median elapsed milliseconds over 3 new processes per cell. The last column divides the first method’s median by the smallest of the other medians. This comparison uses hindsight and counts every launch through exit.

| Job | direct | R | AM | BD | BP | BW | CO | Best alternative | Ratio |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- | ---: |
| [CJ](../applications/reach/CJ/README.md) | 43.55 | 45.21 | 46.80 | 46.48 | 44.41 | 44.50 | 43.90 | CO | 0.992× |
| [G](../applications/reach/G/README.md) | 39.44 | 45.02 | 41.57 | 39.90 | 47.63 | 38.90 | 47.37 | BW | 1.014× |
| [AE](../applications/reach/AE/README.md) | 84.72 | 53.27 | 45.90 | 43.38 | 52.49 | 40.57 | 44.31 | BW | 2.088× |
| [AY](../applications/reach/AY/README.md) | 48.89 | 51.41 | 51.95 | 49.59 | 52.03 | 50.99 | 49.79 | BD | 0.986× |
| [BO](../applications/reach/BO/README.md) | 45.24 | 41.60 | 41.91 | 40.59 | 43.28 | 44.76 | 45.33 | BD | 1.115× |
| [BU](../applications/reach/BU/README.md) | 59.25 | 52.29 | 47.00 | 49.89 | 49.41 | 45.36 | 47.12 | BW | 1.306× |
| Sum | 321.10 | 288.79 | 275.12 | 269.82 | 289.25 | 265.08 | 277.82 | BW | 1.211× |

The final row compares sums of job medians and picks one fixed alternative across all six jobs. Each cell includes file reading, process startup, answer generation and output. The parent checked every byte. Each first call started without a persistent application cache. System caches could be warm.

These are development measurements on one Apple Silicon computer with other project work in progress. They are useful for choosing controls, with no claim about an unseen workload or a universal advantage.
