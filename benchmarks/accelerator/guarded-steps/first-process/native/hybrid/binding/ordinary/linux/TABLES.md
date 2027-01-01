# Debian ARM64 · Ordinary loop timings

From [all observations](measurements) under the [fixed plan](../PLAN.md). Each observation comes from a new Python process. The three internal intervals are import and loading, first computation, and their sum before taking a median. The outer clock includes the rest of the command. Times are means of per-job medians in milliseconds.

CPython 3.13.5, Linux 6.12.111+deb13-cloud-arm64, aarch64.

- libstepfast.so `185bc136b9738caa3d03a69e27ccfe9155f0b94f73d9156ae6f2ca6a2a3beed9`
- stepfast_native.abi3.so `5e73f57ddc4445cdf8b92ab38c9728be369f0603a5a744053f35b90b62fd18e4`
- bytecode `a51d88df9da5a5c19da35ec13745f6d82658fb984bdb59a967f72177fdf78e98`

## Average elapsed time

| Ticks | Pass | Method | Outer ms | Import ms | Call ms | First use ms |
| ---: | ---: | --- | ---: | ---: | ---: | ---: |
| 8 | 1 | plain | 4.974787 | — | 0.004681 | 0.004681 |
| 8 | 1 | expert | 5.017092 | — | 0.007014 | 0.007014 |
| 8 | 1 | source | 7.545195 | 2.885876 | 0.204103 | 3.091052 |
| 8 | 1 | installed | 5.560068 | 0.776192 | 0.336924 | 1.118301 |
| 8 | 1 | best | 4.956526 | — | 0.004316 | 0.004316 |
| 8 | 2 | plain | 4.970746 | — | 0.004604 | 0.004604 |
| 8 | 2 | expert | 4.959996 | — | 0.007112 | 0.007112 |
| 8 | 2 | source | 7.579484 | 2.891164 | 0.202620 | 3.096613 |
| 8 | 2 | installed | 5.490762 | 0.764291 | 0.330290 | 1.092768 |
| 8 | 2 | best | 4.914840 | — | 0.004275 | 0.004275 |
| 1,000,000 | 1 | plain | 117.884800 | — | 112.612126 | 112.612126 |
| 1,000,000 | 1 | expert | 78.088664 | — | 72.790952 | 72.790952 |
| 1,000,000 | 1 | source | 13.047661 | 2.921274 | 5.562666 | 8.475995 |
| 1,000,000 | 1 | installed | 11.142236 | 0.797343 | 5.726606 | 6.515171 |
| 1,000,000 | 1 | best | 76.595381 | — | 71.344656 | 71.344656 |
| 1,000,000 | 2 | plain | 117.939729 | — | 112.352560 | 112.352560 |
| 1,000,000 | 2 | expert | 75.211659 | — | 69.909371 | 69.909371 |
| 1,000,000 | 2 | source | 12.220098 | 2.944399 | 4.536162 | 7.480016 |
| 1,000,000 | 2 | installed | 10.118876 | 0.809231 | 4.665836 | 5.482668 |
| 1,000,000 | 2 | best | 74.482742 | — | 69.175089 | 69.175089 |

Best takes the faster Python control for each job and clock. Both control functions are ready at the start of their inner clocks.

## Ratios

Each row divides the total for the left method by the total on the right. Above one favors the right. Each count requires the same file to clear the threshold on both passes. Worst is the largest right-side time divided by the comparison time for a single file and pass.

| Ticks | Comparison | Pass 1 | Pass 2 | Wins 1 | Wins 2 | Both | Both >1.25× | Both >5× | Both >10× | Worst |
| ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| 8 | Command plain / source | 0.65933 | 0.65582 | 0 | 0 | 0 | 0 | 0 | 0 | g5 pass 2 1.58636× |
| 8 | Command best / source | 0.65691 | 0.64844 | 0 | 0 | 0 | 0 | 0 | 0 | g7 pass 2 1.62977× |
| 8 | Command best / installed | 0.89145 | 0.89511 | 0 | 0 | 0 | 0 | 0 | 0 | g7 pass 2 1.21756× |
| 8 | Command source / installed | 1.35703 | 1.38041 | 12 | 12 | 12 | 12 | 0 | 0 | g4 pass 1 0.795718× |
| 8 | First use plain / source | 0.00151 | 0.00149 | 0 | 0 | 0 | 0 | 0 | 0 | g10 pass 2 1190.54× |
| 8 | First use best / source | 0.00140 | 0.00138 | 0 | 0 | 0 | 0 | 0 | 0 | g3 pass 1 1825.45× |
| 8 | First use best / installed | 0.00386 | 0.00391 | 0 | 0 | 0 | 0 | 0 | 0 | g3 pass 2 631.986× |
| 8 | First use source / installed | 2.76406 | 2.83373 | 12 | 12 | 12 | 12 | 0 | 0 | g6 pass 1 0.379885× |
| 8 | After import plain / source | 0.02293 | 0.02272 | 0 | 0 | 0 | 0 | 0 | 0 | g10 pass 2 79.6499× |
| 8 | After import best / source | 0.02115 | 0.02110 | 0 | 0 | 0 | 0 | 0 | 0 | g3 pass 2 98.1594× |
| 1,000,000 | Command plain / source | 9.03494 | 9.65129 | 12 | 12 | 12 | 12 | 11 | 3 | g12 pass 1 0.299267× |
| 1,000,000 | Command best / source | 5.87043 | 6.09510 | 5 | 5 | 5 | 5 | 5 | 2 | g5 pass 1 3.07545× |
| 1,000,000 | Command best / installed | 6.87433 | 7.36077 | 5 | 5 | 5 | 5 | 5 | 4 | g5 pass 1 2.67389× |
| 1,000,000 | Command source / installed | 1.17101 | 1.20765 | 12 | 12 | 12 | 3 | 0 | 0 | g7 pass 2 0.922007× |
| 1,000,000 | First use plain / source | 13.28601 | 15.02036 | 12 | 12 | 12 | 12 | 11 | 8 | g12 pass 1 0.226341× |
| 1,000,000 | First use best / source | 8.41726 | 9.24799 | 5 | 5 | 5 | 5 | 5 | 5 | g3 pass 1 3189.23× |
| 1,000,000 | First use best / installed | 10.95054 | 12.61705 | 5 | 5 | 5 | 5 | 5 | 5 | g3 pass 1 2206.33× |
| 1,000,000 | First use source / installed | 1.30096 | 1.36430 | 12 | 12 | 12 | 8 | 0 | 0 | g7 pass 2 0.891817× |
| 1,000,000 | After import plain / source | 20.24427 | 24.76820 | 12 | 12 | 12 | 12 | 12 | 11 | g12 pass 1 0.159079× |
| 1,000,000 | After import best / source | 12.82562 | 15.24970 | 5 | 5 | 5 | 5 | 5 | 5 | g3 pass 1 1773.66× |

## Every file at one million iterations

Counts show how many iterations were skipped by polynomial proofs or exact cycles. The four timing ratios are the worse of the two passes for the source translator.

| File | Skipped 1 | Skipped 2 | Command vs plain | Command vs better | First use vs better | After import vs better |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| [g1](../applications/g1.py) | 12,137 | 12,165 | 5.12103 | 0.522981 | 0.000502259 | 0.00122181 |
| [g2](../applications/g2.py) | 0 | 0 | 9.90094 | 8.35605 | 10.5702 | 13.0549 |
| [g3](../applications/g3.py) | 0 | 999,926 | 6.78047 | 0.453912 | 0.000313556 | 0.000563807 |
| [g4](../applications/g4.py) | 999,840 | 999,840 | 15.7016 | 0.63692 | 0.000472836 | 0.00550023 |
| [g5](../applications/g5.py) | 784 | 1,372 | 6.55313 | 0.325155 | 0.000708575 | 0.00096714 |
| [g6](../applications/g6.py) | 0 | 0 | 9.30104 | 9.30104 | 13.5168 | 19.7793 |
| [g7](../applications/g7.py) | 0 | 0 | 9.72471 | 9.51749 | 11.7649 | 14.1571 |
| [g8](../applications/g8.py) | 12,696 | 15,096 | 5.04037 | 0.506882 | 0.000506492 | 0.00108783 |
| [g9](../applications/g9.py) | 0 | 0 | 13.7371 | 13.7371 | 19.8945 | 27.8335 |
| [g10](../applications/g10.py) | 999,654 | 999,645 | 6.37254 | 0.655876 | 0.000691777 | 0.00803042 |
| [g11](../applications/g11.py) | 0 | 0 | 13.7449 | 13.7449 | 23.0991 | 43.703 |
| [g12](../applications/g12.py) | 1,422 | 999,197 | 3.3415 | 0.349786 | 0.00454353 | 0.00646462 |
