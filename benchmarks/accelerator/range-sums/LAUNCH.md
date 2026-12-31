# One nested range sum in a fresh Python process

[Design](COMMANDS.md) · [Code](launch.py) · [Audit](audit_launch.py) · [First pass](measurements/launch-1.jsonl) · [Second pass](measurements/launch-2.jsonl)

At 2.5 million or more terms the ordinary generator expressions took 5.357× and 4.249× the total time of the installed range solver, which won 24 and 24 of the 24 comparisons. At the 25,000-term threshold the corresponding ratios were 0.970× and 0.987×. At outer size four they were 0.915× and 0.954×.

With an outer size of one trillion, the average job median for A was 47.29 and 45.77 ms. The problem-specific shortcuts took 0.939× and 0.949× as long in total. We did not run exhaustive loops at this size.

All 3,600 processes returned the exact expected integer. CPython 3.13.18 and 3.15.3 used the same [portable 0.26.0 release](https://github.com/hugolikesC/speedups/releases/tag/v0.26.0) on one Apple Silicon Mac. The probe runs a single command per answer from just before process creation until exit and output capture. This includes imports, loading the example and its prepared parameters, parsing the formula and validation where needed, and printing the answer. Installation, preparing the file and checking the result are separate. The operating system can keep files and interpreter bytecode warm. Pass two reversed both orders.

## Sums of medians

A calls the standard solver. D runs a direct Python generator, M uses the general rational calculation and X is a formula derived by hand for the given application. These are the same 24 tasks at four scales, with five launches per method per task in each pass. Each ratio divides the rival time by A. A value above one favors A.

| Pass | Scale | Rival | A ms | Rival ms | Ratio | Wins | Ties | Losses | Low | High |
| ---: | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | short | D | 1179.77 | 1079.32 | 0.915× | 3 | 0 | 21 | 0.750× | 1.050× |
| 1 | short | M | 1179.77 | 1270.26 | 1.077× | 20 | 0 | 4 | 0.974× | 1.384× |
| 1 | short | X | 1179.77 | 1070.43 | 0.907× | 2 | 0 | 22 | 0.765× | 1.055× |
| 1 | middle | D | 1150.03 | 1115.88 | 0.970× | 4 | 0 | 20 | 0.880× | 1.078× |
| 1 | middle | M | 1150.03 | 1225.38 | 1.066× | 20 | 0 | 4 | 0.955× | 1.163× |
| 1 | middle | X | 1150.03 | 1066.04 | 0.927× | 1 | 0 | 23 | 0.827× | 1.012× |
| 1 | large | D | 1321.62 | 7080.44 | 5.357× | 24 | 0 | 0 | 3.636× | 8.773× |
| 1 | large | M | 1321.62 | 1387.55 | 1.050× | 18 | 0 | 6 | 0.839× | 1.435× |
| 1 | large | X | 1321.62 | 1226.52 | 0.928× | 5 | 0 | 19 | 0.780× | 1.390× |
| 1 | trillion | M | 1134.90 | 1215.02 | 1.071× | 22 | 0 | 2 | 0.938× | 1.210× |
| 1 | trillion | X | 1134.90 | 1066.09 | 0.939× | 4 | 0 | 20 | 0.822× | 1.028× |
| 2 | short | D | 1131.41 | 1079.25 | 0.954× | 5 | 0 | 19 | 0.710× | 1.167× |
| 2 | short | M | 1131.41 | 1154.01 | 1.020× | 17 | 0 | 7 | 0.786× | 1.330× |
| 2 | short | X | 1131.41 | 1069.27 | 0.945× | 5 | 0 | 19 | 0.743× | 1.160× |
| 2 | middle | D | 1130.99 | 1116.08 | 0.987× | 12 | 0 | 12 | 0.828× | 1.184× |
| 2 | middle | M | 1130.99 | 1197.63 | 1.059× | 14 | 0 | 10 | 0.883× | 1.359× |
| 2 | middle | X | 1130.99 | 1087.48 | 0.962× | 8 | 0 | 16 | 0.810× | 1.134× |
| 2 | large | D | 1199.20 | 5095.16 | 4.249× | 24 | 0 | 0 | 3.018× | 7.573× |
| 2 | large | M | 1199.20 | 1233.36 | 1.028× | 15 | 0 | 9 | 0.860× | 1.260× |
| 2 | large | X | 1199.20 | 1119.31 | 0.933× | 5 | 0 | 19 | 0.715× | 1.272× |
| 2 | trillion | M | 1098.38 | 1117.09 | 1.017× | 16 | 0 | 8 | 0.844× | 1.233× |
| 2 | trillion | X | 1098.38 | 1042.37 | 0.949× | 4 | 0 | 20 | 0.831× | 1.154× |

## Predefined targets

At each scale, require twice the speed in total and no individual loss over 10% in either pass. A dash means the comparison was omitted.

| Scale | Against D | Against M | Against X |
| --- | --- | --- | --- |
| short | No | No | No |
| middle | No | No | No |
| large | Yes | No | No |
| trillion | — | No | No |

## Pass 1 job medians in milliseconds

The terms column counts index combinations. It is independent of the measured time.

| Problem | Scale | Loops | Outer size | Terms | A | D | M | X |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| [D](loop/D/README.md) | short | 2 | 4 | 10 | 70.403 | 52.813 | 69.162 | 57.275 |
| [G](loop/G/README.md) | short | 3 | 4 | 4 | 45.562 | 43.115 | 49.785 | 43.312 |
| [R](loop/R/README.md) | short | 4 | 4 | 35 | 44.630 | 45.381 | 51.038 | 42.899 |
| [V](loop/V/README.md) | short | 2 | 4 | 6 | 43.034 | 38.311 | 46.094 | 39.666 |
| [AA](loop/AA/README.md) | short | 3 | 4 | 4 | 46.887 | 41.697 | 47.340 | 48.478 |
| [AE](loop/AE/README.md) | short | 4 | 4 | 80 | 52.655 | 52.825 | 55.463 | 48.726 |
| [AM](loop/AM/README.md) | short | 2 | 4 | 6 | 51.791 | 42.687 | 54.313 | 47.769 |
| [AN](loop/AN/README.md) | short | 3 | 4 | 64 | 47.822 | 45.276 | 51.900 | 42.623 |
| [AS](loop/AS/README.md) | short | 4 | 4 | 5 | 51.445 | 46.989 | 58.835 | 49.030 |
| [AY](loop/AY/README.md) | short | 2 | 4 | 16 | 46.378 | 42.976 | 48.133 | 39.719 |
| [BD](loop/BD/README.md) | short | 3 | 4 | 4 | 45.739 | 38.779 | 49.032 | 39.501 |
| [BH](loop/BH/README.md) | short | 4 | 4 | 100 | 47.459 | 42.040 | 52.046 | 40.300 |
| [BJ](loop/BJ/README.md) | short | 2 | 4 | 6 | 48.088 | 46.648 | 47.108 | 43.828 |
| [BO](loop/BO/README.md) | short | 3 | 4 | 30 | 57.220 | 53.354 | 79.198 | 43.801 |
| [BP](loop/BP/README.md) | short | 4 | 4 | 35 | 48.195 | 45.918 | 53.387 | 43.572 |
| [BQ](loop/BQ/README.md) | short | 2 | 4 | 14 | 48.641 | 42.549 | 47.972 | 42.261 |
| [BT](loop/BT/README.md) | short | 3 | 4 | 20 | 44.797 | 41.105 | 51.638 | 40.840 |
| [BU](loop/BU/README.md) | short | 4 | 4 | 35 | 44.861 | 41.281 | 47.209 | 42.620 |
| [BW](loop/BW/README.md) | short | 2 | 4 | 16 | 51.680 | 47.090 | 50.342 | 47.566 |
| [BY](loop/BY/README.md) | short | 3 | 4 | 30 | 46.386 | 43.619 | 50.344 | 42.604 |
| [CI](loop/CI/README.md) | short | 4 | 4 | 1 | 52.640 | 47.217 | 55.868 | 43.866 |
| [CJ](loop/CJ/README.md) | short | 2 | 4 | 10 | 54.761 | 50.320 | 58.831 | 51.285 |
| [CO](loop/CO/README.md) | short | 3 | 4 | 40 | 47.502 | 49.879 | 50.561 | 50.131 |
| [CR](loop/CR/README.md) | short | 4 | 4 | 35 | 41.197 | 37.448 | 44.659 | 38.761 |
| [D](loop/D/README.md) | middle | 2 | 224 | 25,200 | 51.058 | 48.979 | 51.678 | 50.324 |
| [G](loop/G/README.md) | middle | 3 | 55 | 26,235 | 46.851 | 45.240 | 48.786 | 42.237 |
| [R](loop/R/README.md) | middle | 4 | 27 | 27,405 | 50.252 | 49.781 | 52.025 | 41.542 |
| [V](loop/V/README.md) | middle | 2 | 225 | 25,200 | 43.103 | 41.750 | 48.449 | 42.111 |
| [AA](loop/AA/README.md) | middle | 3 | 55 | 26,235 | 43.785 | 45.620 | 50.934 | 42.773 |
| [AE](loop/AE/README.md) | middle | 4 | 17 | 27,744 | 47.053 | 42.302 | 50.128 | 43.283 |
| [AM](loop/AM/README.md) | middle | 2 | 225 | 25,200 | 48.097 | 44.788 | 55.513 | 42.975 |
| [AN](loop/AN/README.md) | middle | 3 | 30 | 27,000 | 44.590 | 46.866 | 49.952 | 41.746 |
| [AS](loop/AS/README.md) | middle | 4 | 29 | 27,405 | 46.020 | 45.248 | 51.375 | 41.513 |
| [AY](loop/AY/README.md) | middle | 2 | 159 | 25,281 | 49.212 | 53.031 | 48.048 | 43.502 |
| [BD](loop/BD/README.md) | middle | 3 | 55 | 26,235 | 47.270 | 41.607 | 48.127 | 44.110 |
| [BH](loop/BH/README.md) | middle | 4 | 18 | 29,241 | 44.639 | 43.884 | 47.679 | 45.190 |
| [BJ](loop/BJ/README.md) | middle | 2 | 225 | 25,200 | 51.411 | 49.251 | 55.026 | 47.923 |
| [BO](loop/BO/README.md) | middle | 3 | 42 | 25,585 | 46.243 | 45.205 | 53.671 | 44.448 |
| [BP](loop/BP/README.md) | middle | 4 | 27 | 27,405 | 52.259 | 49.130 | 49.895 | 47.352 |
| [BQ](loop/BQ/README.md) | middle | 2 | 223 | 25,199 | 48.889 | 45.330 | 47.744 | 43.178 |
| [BT](loop/BT/README.md) | middle | 3 | 53 | 26,235 | 49.590 | 52.554 | 57.178 | 46.825 |
| [BU](loop/BU/README.md) | middle | 4 | 27 | 27,405 | 48.781 | 45.641 | 53.572 | 46.037 |
| [BW](loop/BW/README.md) | middle | 2 | 159 | 25,281 | 44.230 | 44.175 | 48.935 | 43.157 |
| [BY](loop/BY/README.md) | middle | 3 | 42 | 25,585 | 54.090 | 50.730 | 55.774 | 46.845 |
| [CI](loop/CI/README.md) | middle | 4 | 30 | 27,405 | 49.707 | 48.857 | 50.091 | 46.724 |
| [CJ](loop/CJ/README.md) | middle | 2 | 224 | 25,200 | 47.222 | 45.803 | 49.631 | 46.872 |
| [CO](loop/CO/README.md) | middle | 3 | 37 | 26,011 | 47.514 | 45.565 | 53.242 | 43.055 |
| [CR](loop/CR/README.md) | middle | 4 | 27 | 27,405 | 48.164 | 44.540 | 47.927 | 42.316 |
| [D](loop/D/README.md) | large | 2 | 2,236 | 2,500,966 | 55.273 | 289.555 | 56.041 | 46.233 |
| [G](loop/G/README.md) | large | 3 | 248 | 2,511,496 | 49.289 | 238.298 | 56.283 | 45.266 |
| [R](loop/R/README.md) | large | 4 | 87 | 2,555,190 | 55.808 | 203.990 | 58.559 | 62.834 |
| [V](loop/V/README.md) | large | 2 | 2,237 | 2,500,966 | 50.509 | 218.905 | 53.736 | 50.755 |
| [AA](loop/AA/README.md) | large | 3 | 248 | 2,511,496 | 63.889 | 304.973 | 57.889 | 50.122 |
| [AE](loop/AE/README.md) | large | 4 | 53 | 2,629,224 | 53.398 | 194.148 | 62.622 | 52.961 |
| [AM](loop/AM/README.md) | large | 2 | 2,237 | 2,500,966 | 54.584 | 383.450 | 63.374 | 75.870 |
| [AN](loop/AN/README.md) | large | 3 | 136 | 2,515,456 | 60.039 | 351.895 | 60.291 | 51.233 |
| [AS](loop/AS/README.md) | large | 4 | 89 | 2,555,190 | 65.085 | 360.784 | 57.542 | 50.788 |
| [AY](loop/AY/README.md) | large | 2 | 1,582 | 2,502,724 | 66.371 | 459.001 | 55.692 | 52.164 |
| [BD](loop/BD/README.md) | large | 3 | 248 | 2,511,496 | 47.187 | 207.019 | 51.229 | 44.835 |
| [BH](loop/BH/README.md) | large | 4 | 56 | 2,547,216 | 53.561 | 270.873 | 59.670 | 48.817 |
| [BJ](loop/BJ/README.md) | large | 2 | 2,237 | 2,500,966 | 52.421 | 407.050 | 56.796 | 48.716 |
| [BO](loop/BO/README.md) | large | 3 | 196 | 2,529,086 | 47.815 | 219.958 | 53.346 | 50.795 |
| [BP](loop/BP/README.md) | large | 4 | 87 | 2,555,190 | 49.655 | 251.104 | 60.997 | 47.647 |
| [BQ](loop/BQ/README.md) | large | 2 | 2,235 | 2,500,965 | 53.349 | 283.337 | 55.913 | 49.314 |
| [BT](loop/BT/README.md) | large | 3 | 246 | 2,511,496 | 53.602 | 333.742 | 51.428 | 43.692 |
| [BU](loop/BU/README.md) | large | 4 | 87 | 2,555,190 | 51.591 | 237.323 | 52.487 | 46.435 |
| [BW](loop/BW/README.md) | large | 2 | 1,582 | 2,502,724 | 51.926 | 455.563 | 52.733 | 48.159 |
| [BY](loop/BY/README.md) | large | 3 | 196 | 2,529,086 | 48.222 | 276.669 | 69.174 | 53.060 |
| [CI](loop/CI/README.md) | large | 4 | 90 | 2,555,190 | 56.533 | 258.986 | 65.117 | 46.354 |
| [CJ](loop/CJ/README.md) | large | 2 | 2,236 | 2,500,966 | 54.651 | 244.835 | 57.687 | 53.908 |
| [CO](loop/CO/README.md) | large | 3 | 171 | 2,514,726 | 64.150 | 397.477 | 63.526 | 54.128 |
| [CR](loop/CR/README.md) | large | 4 | 87 | 2,555,190 | 62.707 | 231.505 | 55.421 | 52.435 |
| [D](loop/D/README.md) | trillion | 2 | 1,000,000,000,000 | 500,000,000,000,500,000,000,000 | 52.169 | — | 52.941 | 51.475 |
| [G](loop/G/README.md) | trillion | 3 | 1,000,000,000,000 | 166,666,666,666,166,666,666,667,000,000,000,000 | 45.966 | — | 48.352 | 41.329 |
| [R](loop/R/README.md) | trillion | 4 | 1,000,000,000,000 | 41,666,666,666,916,666,666,667,125,000,000,000,250,000,000,000 | 47.006 | — | 52.115 | 45.012 |
| [V](loop/V/README.md) | trillion | 2 | 1,000,000,000,000 | 499,999,999,999,500,000,000,000 | 46.840 | — | 56.672 | 45.394 |
| [AA](loop/AA/README.md) | trillion | 3 | 1,000,000,000,000 | 166,666,666,666,166,666,666,667,000,000,000,000 | 44.701 | — | 50.490 | 45.945 |
| [AE](loop/AE/README.md) | trillion | 4 | 1,000,000,000,000 | 333,333,333,333,333,333,333,333,000,000,000,000,000,000,000,000 | 49.300 | — | 52.569 | 50.361 |
| [AM](loop/AM/README.md) | trillion | 2 | 1,000,000,000,000 | 499,999,999,999,500,000,000,000 | 44.779 | — | 49.256 | 45.161 |
| [AN](loop/AN/README.md) | trillion | 3 | 1,000,000,000,000 | 1,000,000,000,000,000,000,000,000,000,000,000,000 | 45.025 | — | 47.373 | 43.874 |
| [AS](loop/AS/README.md) | trillion | 4 | 1,000,000,000,000 | 41,666,666,666,583,333,333,333,291,666,666,666,750,000,000,000 | 51.340 | — | 57.834 | 45.032 |
| [AY](loop/AY/README.md) | trillion | 2 | 1,000,000,000,000 | 1,000,000,000,000,000,000,000,000 | 49.152 | — | 53.095 | 48.715 |
| [BD](loop/BD/README.md) | trillion | 3 | 1,000,000,000,000 | 166,666,666,666,166,666,666,667,000,000,000,000 | 45.040 | — | 52.395 | 45.406 |
| [BH](loop/BH/README.md) | trillion | 4 | 1,000,000,000,000 | 250,000,000,000,500,000,000,000,250,000,000,000,000,000,000,000 | 44.998 | — | 49.693 | 43.681 |
| [BJ](loop/BJ/README.md) | trillion | 2 | 1,000,000,000,000 | 499,999,999,999,500,000,000,000 | 48.945 | — | 47.804 | 42.392 |
| [BO](loop/BO/README.md) | trillion | 3 | 1,000,000,000,000 | 333,333,333,333,833,333,333,333,500,000,000,000 | 49.573 | — | 51.818 | 45.243 |
| [BP](loop/BP/README.md) | trillion | 4 | 1,000,000,000,000 | 41,666,666,666,916,666,666,667,125,000,000,000,250,000,000,000 | 47.026 | — | 49.353 | 46.840 |
| [BQ](loop/BQ/README.md) | trillion | 2 | 1,000,000,000,000 | 500,000,000,001,500,000,000,000 | 46.811 | — | 51.658 | 43.298 |
| [BT](loop/BT/README.md) | trillion | 3 | 1,000,000,000,000 | 166,666,666,667,166,666,666,667,000,000,000,000 | 45.416 | — | 47.111 | 41.807 |
| [BU](loop/BU/README.md) | trillion | 4 | 1,000,000,000,000 | 41,666,666,666,916,666,666,667,125,000,000,000,250,000,000,000 | 44.480 | — | 45.510 | 39.684 |
| [BW](loop/BW/README.md) | trillion | 2 | 1,000,000,000,000 | 1,000,000,000,000,000,000,000,000 | 50.448 | — | 53.210 | 46.538 |
| [BY](loop/BY/README.md) | trillion | 3 | 1,000,000,000,000 | 333,333,333,333,833,333,333,333,500,000,000,000 | 41.242 | — | 49.534 | 37.366 |
| [CI](loop/CI/README.md) | trillion | 4 | 1,000,000,000,000 | 41,666,666,666,416,666,666,667,124,999,999,999,750,000,000,000 | 53.575 | — | 50.260 | 44.020 |
| [CJ](loop/CJ/README.md) | trillion | 2 | 1,000,000,000,000 | 500,000,000,000,500,000,000,000 | 53.414 | — | 54.817 | 44.454 |
| [CO](loop/CO/README.md) | trillion | 3 | 1,000,000,000,000 | 500,000,000,000,500,000,000,000,000,000,000,000 | 43.618 | — | 45.706 | 42.562 |
| [CR](loop/CR/README.md) | trillion | 4 | 1,000,000,000,000 | 41,666,666,666,916,666,666,667,125,000,000,000,250,000,000,000 | 44.039 | — | 45.454 | 40.505 |

## Pass 2 job medians in milliseconds

The terms column counts index combinations. It is independent of the measured time.

| Problem | Scale | Loops | Outer size | Terms | A | D | M | X |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| [D](loop/D/README.md) | short | 2 | 4 | 10 | 42.468 | 49.552 | 56.494 | 45.753 |
| [G](loop/G/README.md) | short | 3 | 4 | 4 | 48.861 | 46.610 | 48.633 | 42.530 |
| [R](loop/R/README.md) | short | 4 | 4 | 35 | 44.153 | 43.664 | 48.333 | 43.764 |
| [V](loop/V/README.md) | short | 2 | 4 | 6 | 41.723 | 36.967 | 42.746 | 39.404 |
| [AA](loop/AA/README.md) | short | 3 | 4 | 4 | 42.268 | 41.409 | 42.074 | 42.744 |
| [AE](loop/AE/README.md) | short | 4 | 4 | 80 | 41.370 | 40.600 | 44.227 | 39.587 |
| [AM](loop/AM/README.md) | short | 2 | 4 | 6 | 44.256 | 44.790 | 46.164 | 44.106 |
| [AN](loop/AN/README.md) | short | 3 | 4 | 64 | 44.438 | 41.381 | 47.163 | 41.767 |
| [AS](loop/AS/README.md) | short | 4 | 4 | 5 | 42.021 | 39.847 | 42.151 | 43.439 |
| [AY](loop/AY/README.md) | short | 2 | 4 | 16 | 55.278 | 53.689 | 58.959 | 54.054 |
| [BD](loop/BD/README.md) | short | 3 | 4 | 4 | 42.288 | 41.193 | 44.691 | 38.624 |
| [BH](loop/BH/README.md) | short | 4 | 4 | 100 | 47.367 | 44.566 | 48.490 | 44.540 |
| [BJ](loop/BJ/README.md) | short | 2 | 4 | 6 | 48.447 | 43.089 | 43.913 | 46.091 |
| [BO](loop/BO/README.md) | short | 3 | 4 | 30 | 58.275 | 55.366 | 60.024 | 56.487 |
| [BP](loop/BP/README.md) | short | 4 | 4 | 35 | 41.397 | 40.160 | 42.363 | 41.626 |
| [BQ](loop/BQ/README.md) | short | 2 | 4 | 14 | 40.751 | 42.935 | 46.608 | 47.285 |
| [BT](loop/BT/README.md) | short | 3 | 4 | 20 | 41.523 | 37.204 | 44.728 | 40.264 |
| [BU](loop/BU/README.md) | short | 4 | 4 | 35 | 48.271 | 43.342 | 51.679 | 47.053 |
| [BW](loop/BW/README.md) | short | 2 | 4 | 16 | 48.118 | 49.479 | 46.779 | 45.081 |
| [BY](loop/BY/README.md) | short | 3 | 4 | 30 | 63.261 | 44.920 | 49.712 | 47.004 |
| [CI](loop/CI/README.md) | short | 4 | 4 | 1 | 51.882 | 48.391 | 49.662 | 43.608 |
| [CJ](loop/CJ/README.md) | short | 2 | 4 | 10 | 46.977 | 45.141 | 47.944 | 43.726 |
| [CO](loop/CO/README.md) | short | 3 | 4 | 40 | 55.511 | 46.324 | 49.884 | 41.469 |
| [CR](loop/CR/README.md) | short | 4 | 4 | 35 | 50.509 | 58.631 | 50.588 | 49.264 |
| [D](loop/D/README.md) | middle | 2 | 224 | 25,200 | 51.215 | 46.901 | 45.242 | 41.508 |
| [G](loop/G/README.md) | middle | 3 | 55 | 26,235 | 54.641 | 64.709 | 74.239 | 56.538 |
| [R](loop/R/README.md) | middle | 4 | 27 | 27,405 | 50.018 | 45.313 | 48.198 | 49.815 |
| [V](loop/V/README.md) | middle | 2 | 225 | 25,200 | 37.708 | 39.869 | 43.391 | 37.005 |
| [AA](loop/AA/README.md) | middle | 3 | 55 | 26,235 | 43.712 | 40.925 | 53.510 | 40.002 |
| [AE](loop/AE/README.md) | middle | 4 | 17 | 27,744 | 57.303 | 49.562 | 55.365 | 52.602 |
| [AM](loop/AM/README.md) | middle | 2 | 225 | 25,200 | 50.699 | 44.761 | 48.467 | 47.209 |
| [AN](loop/AN/README.md) | middle | 3 | 30 | 27,000 | 45.071 | 50.322 | 54.745 | 51.104 |
| [AS](loop/AS/README.md) | middle | 4 | 29 | 27,405 | 48.463 | 45.147 | 46.247 | 42.248 |
| [AY](loop/AY/README.md) | middle | 2 | 159 | 25,281 | 50.342 | 47.247 | 45.573 | 49.442 |
| [BD](loop/BD/README.md) | middle | 3 | 55 | 26,235 | 44.349 | 44.821 | 43.944 | 40.920 |
| [BH](loop/BH/README.md) | middle | 4 | 18 | 29,241 | 46.913 | 40.149 | 57.194 | 40.960 |
| [BJ](loop/BJ/README.md) | middle | 2 | 225 | 25,200 | 45.380 | 45.054 | 47.768 | 49.929 |
| [BO](loop/BO/README.md) | middle | 3 | 42 | 25,585 | 43.608 | 44.445 | 49.325 | 41.639 |
| [BP](loop/BP/README.md) | middle | 4 | 27 | 27,405 | 48.446 | 45.429 | 56.762 | 51.252 |
| [BQ](loop/BQ/README.md) | middle | 2 | 223 | 25,199 | 44.195 | 47.004 | 50.295 | 47.530 |
| [BT](loop/BT/README.md) | middle | 3 | 53 | 26,235 | 41.569 | 45.059 | 44.250 | 35.165 |
| [BU](loop/BU/README.md) | middle | 4 | 27 | 27,405 | 50.542 | 41.840 | 53.545 | 45.448 |
| [BW](loop/BW/README.md) | middle | 2 | 159 | 25,281 | 47.328 | 48.596 | 46.388 | 44.683 |
| [BY](loop/BY/README.md) | middle | 3 | 42 | 25,585 | 43.605 | 43.989 | 44.882 | 38.999 |
| [CI](loop/CI/README.md) | middle | 4 | 30 | 27,405 | 48.820 | 55.020 | 52.938 | 49.230 |
| [CJ](loop/CJ/README.md) | middle | 2 | 224 | 25,200 | 52.037 | 46.905 | 46.353 | 42.940 |
| [CO](loop/CO/README.md) | middle | 3 | 37 | 26,011 | 44.757 | 47.075 | 42.908 | 48.651 |
| [CR](loop/CR/README.md) | middle | 4 | 27 | 27,405 | 40.269 | 45.940 | 46.097 | 42.662 |
| [D](loop/D/README.md) | large | 2 | 2,236 | 2,500,966 | 50.417 | 217.390 | 50.768 | 47.343 |
| [G](loop/G/README.md) | large | 3 | 248 | 2,511,496 | 57.167 | 191.888 | 49.179 | 47.687 |
| [R](loop/R/README.md) | large | 4 | 87 | 2,555,190 | 50.409 | 157.586 | 60.570 | 49.981 |
| [V](loop/V/README.md) | large | 2 | 2,237 | 2,500,966 | 46.647 | 175.156 | 48.843 | 44.186 |
| [AA](loop/AA/README.md) | large | 3 | 248 | 2,511,496 | 46.416 | 198.442 | 44.598 | 55.958 |
| [AE](loop/AE/README.md) | large | 4 | 53 | 2,629,224 | 51.314 | 173.316 | 53.837 | 48.046 |
| [AM](loop/AM/README.md) | large | 2 | 2,237 | 2,500,966 | 46.237 | 247.880 | 50.791 | 43.999 |
| [AN](loop/AN/README.md) | large | 3 | 136 | 2,515,456 | 60.354 | 218.631 | 59.043 | 44.405 |
| [AS](loop/AS/README.md) | large | 4 | 89 | 2,555,190 | 52.498 | 197.705 | 50.506 | 48.705 |
| [AY](loop/AY/README.md) | large | 2 | 1,582 | 2,502,724 | 57.972 | 439.036 | 52.683 | 41.435 |
| [BD](loop/BD/README.md) | large | 3 | 248 | 2,511,496 | 47.909 | 157.238 | 48.319 | 43.293 |
| [BH](loop/BH/README.md) | large | 4 | 56 | 2,547,216 | 45.765 | 193.923 | 52.291 | 58.224 |
| [BJ](loop/BJ/README.md) | large | 2 | 2,237 | 2,500,966 | 47.961 | 311.749 | 50.747 | 47.004 |
| [BO](loop/BO/README.md) | large | 3 | 196 | 2,529,086 | 48.846 | 147.412 | 49.059 | 48.862 |
| [BP](loop/BP/README.md) | large | 4 | 87 | 2,555,190 | 49.991 | 188.794 | 53.909 | 43.297 |
| [BQ](loop/BQ/README.md) | large | 2 | 2,235 | 2,500,965 | 49.488 | 195.270 | 53.588 | 45.443 |
| [BT](loop/BT/README.md) | large | 3 | 246 | 2,511,496 | 48.606 | 215.652 | 44.549 | 41.603 |
| [BU](loop/BU/README.md) | large | 4 | 87 | 2,555,190 | 48.160 | 193.102 | 52.596 | 46.208 |
| [BW](loop/BW/README.md) | large | 2 | 1,582 | 2,502,724 | 46.544 | 275.276 | 58.630 | 47.376 |
| [BY](loop/BY/README.md) | large | 3 | 196 | 2,529,086 | 50.121 | 171.170 | 50.950 | 43.122 |
| [CI](loop/CI/README.md) | large | 4 | 90 | 2,555,190 | 48.151 | 181.102 | 53.232 | 53.546 |
| [CJ](loop/CJ/README.md) | large | 2 | 2,236 | 2,500,966 | 51.627 | 180.679 | 50.951 | 47.236 |
| [CO](loop/CO/README.md) | large | 3 | 171 | 2,514,726 | 51.329 | 259.959 | 48.995 | 43.111 |
| [CR](loop/CR/README.md) | large | 4 | 87 | 2,555,190 | 45.270 | 206.799 | 44.723 | 39.244 |
| [D](loop/D/README.md) | trillion | 2 | 1,000,000,000,000 | 500,000,000,000,500,000,000,000 | 53.772 | — | 49.514 | 50.513 |
| [G](loop/G/README.md) | trillion | 3 | 1,000,000,000,000 | 166,666,666,666,166,666,666,667,000,000,000,000 | 51.774 | — | 49.164 | 48.247 |
| [R](loop/R/README.md) | trillion | 4 | 1,000,000,000,000 | 41,666,666,666,916,666,666,667,125,000,000,000,250,000,000,000 | 43.325 | — | 46.515 | 46.666 |
| [V](loop/V/README.md) | trillion | 2 | 1,000,000,000,000 | 499,999,999,999,500,000,000,000 | 42.737 | — | 43.673 | 43.025 |
| [AA](loop/AA/README.md) | trillion | 3 | 1,000,000,000,000 | 166,666,666,666,166,666,666,667,000,000,000,000 | 41.563 | — | 51.246 | 44.743 |
| [AE](loop/AE/README.md) | trillion | 4 | 1,000,000,000,000 | 333,333,333,333,333,333,333,333,000,000,000,000,000,000,000,000 | 44.645 | — | 52.458 | 44.213 |
| [AM](loop/AM/README.md) | trillion | 2 | 1,000,000,000,000 | 499,999,999,999,500,000,000,000 | 40.486 | — | 43.007 | 39.728 |
| [AN](loop/AN/README.md) | trillion | 3 | 1,000,000,000,000 | 1,000,000,000,000,000,000,000,000,000,000,000,000 | 44.366 | — | 45.721 | 40.705 |
| [AS](loop/AS/README.md) | trillion | 4 | 1,000,000,000,000 | 41,666,666,666,583,333,333,333,291,666,666,666,750,000,000,000 | 49.856 | — | 44.499 | 46.665 |
| [AY](loop/AY/README.md) | trillion | 2 | 1,000,000,000,000 | 1,000,000,000,000,000,000,000,000 | 48.828 | — | 48.504 | 41.416 |
| [BD](loop/BD/README.md) | trillion | 3 | 1,000,000,000,000 | 166,666,666,666,166,666,666,667,000,000,000,000 | 40.122 | — | 41.690 | 39.575 |
| [BH](loop/BH/README.md) | trillion | 4 | 1,000,000,000,000 | 250,000,000,000,500,000,000,000,250,000,000,000,000,000,000,000 | 42.748 | — | 45.054 | 41.271 |
| [BJ](loop/BJ/README.md) | trillion | 2 | 1,000,000,000,000 | 499,999,999,999,500,000,000,000 | 56.241 | — | 47.468 | 46.745 |
| [BO](loop/BO/README.md) | trillion | 3 | 1,000,000,000,000 | 333,333,333,333,833,333,333,333,500,000,000,000 | 41.685 | — | 43.139 | 41.276 |
| [BP](loop/BP/README.md) | trillion | 4 | 1,000,000,000,000 | 41,666,666,666,916,666,666,667,125,000,000,000,250,000,000,000 | 58.611 | — | 52.164 | 50.090 |
| [BQ](loop/BQ/README.md) | trillion | 2 | 1,000,000,000,000 | 500,000,000,001,500,000,000,000 | 45.629 | — | 41.755 | 39.261 |
| [BT](loop/BT/README.md) | trillion | 3 | 1,000,000,000,000 | 166,666,666,667,166,666,666,667,000,000,000,000 | 41.436 | — | 48.004 | 47.797 |
| [BU](loop/BU/README.md) | trillion | 4 | 1,000,000,000,000 | 41,666,666,666,916,666,666,667,125,000,000,000,250,000,000,000 | 42.681 | — | 46.331 | 40.290 |
| [BW](loop/BW/README.md) | trillion | 2 | 1,000,000,000,000 | 1,000,000,000,000,000,000,000,000 | 41.356 | — | 44.623 | 39.472 |
| [BY](loop/BY/README.md) | trillion | 3 | 1,000,000,000,000 | 333,333,333,333,833,333,333,333,500,000,000,000 | 45.705 | — | 46.019 | 43.036 |
| [CI](loop/CI/README.md) | trillion | 4 | 1,000,000,000,000 | 41,666,666,666,416,666,666,667,124,999,999,999,750,000,000,000 | 50.323 | — | 53.132 | 46.149 |
| [CJ](loop/CJ/README.md) | trillion | 2 | 1,000,000,000,000 | 500,000,000,000,500,000,000,000 | 45.529 | — | 47.900 | 43.245 |
| [CO](loop/CO/README.md) | trillion | 3 | 1,000,000,000,000 | 500,000,000,000,500,000,000,000,000,000,000,000 | 41.231 | — | 42.486 | 40.239 |
| [CR](loop/CR/README.md) | trillion | 4 | 1,000,000,000,000 | 41,666,666,666,916,666,666,667,125,000,000,000,250,000,000,000 | 43.725 | — | 43.022 | 38.007 |
