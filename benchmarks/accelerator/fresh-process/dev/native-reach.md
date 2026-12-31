# Reach development runs

[Raw nanoseconds](native-reach.json) · [Source of the inputs](../applications/reach/) · [Measurement code](../develop.py)

Runtime native. Each job has 6,144 input items and 3,072 requests. The table shows median elapsed milliseconds over 5 new processes per cell. The last column divides the first method’s median by the smallest of the other medians. This comparison uses hindsight and counts every launch through exit.

| Job | 0 | 1 | 2 | 3 | 4 | 5 | Best alternative | Ratio |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | --- | ---: |
| [CJ](../applications/reach/CJ/README.md) | 12.31 | 12.45 | 10.87 | 12.62 | 12.25 | 11.32 | 2 | 1.132× |
| [G](../applications/reach/G/README.md) | 10.89 | 10.58 | 9.86 | 10.01 | 10.23 | 10.06 | 2 | 1.105× |
| [AE](../applications/reach/AE/README.md) | 20.03 | 10.54 | 10.71 | 11.26 | 10.41 | 11.46 | 4 | 1.923× |
| [AY](../applications/reach/AY/README.md) | 9.81 | 11.30 | 9.50 | 9.40 | 9.59 | 10.68 | 3 | 1.044× |
| [BO](../applications/reach/BO/README.md) | 8.88 | 8.32 | 7.40 | 7.65 | 7.20 | 6.84 | 5 | 1.299× |
| [BU](../applications/reach/BU/README.md) | 11.38 | 13.67 | 8.88 | 9.57 | 9.42 | 9.20 | 2 | 1.281× |
| Sum | 73.30 | 66.85 | 57.21 | 60.51 | 59.10 | 59.55 | 2 | 1.281× |

The final row compares sums of job medians and picks one fixed alternative across all six jobs. Each cell includes file reading, process startup, answer generation and output. The parent checked every byte. Each first call started without a persistent application cache. System caches could be warm.

These are development measurements on one Apple Silicon computer with other project work in progress. They are useful for choosing controls, with no claim about an unseen workload or a universal advantage.
