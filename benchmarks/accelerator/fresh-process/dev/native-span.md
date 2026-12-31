# Span development runs

[Raw nanoseconds](native-span.json) · [Source of the inputs](../applications/span/) · [Measurement code](../develop.py)

Runtime native. Each job has 32,768 input items and 3,072 requests. The table shows median elapsed milliseconds over 5 new processes per cell. The last column divides the first method’s median by the smallest of the other medians. This comparison uses hindsight and counts every launch through exit.

| Job | 0 | 1 | 2 | 3 | 4 | 5 | Best alternative | Ratio |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | --- | ---: |
| [CO](../applications/span/CO/README.md) | 19.28 | 6.96 | 6.90 | 7.07 | 7.41 | 7.07 | 2 | 2.794× |
| [R](../applications/span/R/README.md) | 8.22 | 8.65 | 8.09 | 8.10 | 7.99 | 8.09 | 4 | 1.029× |
| [AM](../applications/span/AM/README.md) | 7.66 | 7.03 | 7.05 | 7.02 | 7.34 | 11.64 | 3 | 1.090× |
| [BD](../applications/span/BD/README.md) | 10.47 | 9.20 | 11.57 | 11.84 | 10.58 | 11.64 | 1 | 1.139× |
| [BP](../applications/span/BP/README.md) | 16.58 | 8.90 | 9.45 | 8.04 | 7.48 | 8.33 | 4 | 2.218× |
| [BW](../applications/span/BW/README.md) | 7.85 | 7.80 | 7.89 | 7.87 | 7.51 | 7.94 | 4 | 1.046× |
| Sum | 70.07 | 48.54 | 50.97 | 49.94 | 48.30 | 54.70 | 4 | 1.451× |

The final row compares sums of job medians and picks one fixed alternative across all six jobs. Each cell includes file reading, process startup, answer generation and output. The parent checked every byte. Each first call started without a persistent application cache. System caches could be warm.

These are development measurements on one Apple Silicon computer with other project work in progress. They are useful for choosing controls, with no claim about an unseen workload or a universal advantage.
