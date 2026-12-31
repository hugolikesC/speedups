# One exact table query from launch to process exit

[Plan](DESIGN.md) · [Selection](SCREEN.md) · [Verification](audit.py) · [Pass one](measurements/commands-1.jsonl) · [Pass two](measurements/commands-2.jsonl) · [Refusals](measurements/declines.jsonl)

On 72 reserved jobs the installed Python solver took 4.694× and 3.904× the time of the selected Go command in total. The latter finished first on 72 and 72 jobs. Direct Python loops took 16.295× and 12.063× as long, while the other general Go path took 1.031× and 0.950× as long.

For the large reserved jobs the direct loops took 34.585× and 24.348× the time of the command. On the 24 familiar document queries the ratios were 34.213× and 26.111×. The compiled document specialists took 1.034× and 1.076× as long. The separate four-table control was also used for selection. Neither transfer group is held out.

A uses AM directly. B uses V with the same general reader. P uses the portable [0.24.0 Python release](https://github.com/hugolikesC/speedups/releases/tag/v0.24.0). D runs literal Python code written for the question. X uses a compiled formula for a known question. Like D, X need not parse a formula. B and X share a control binary. Comparisons across languages include the cost of the runtime, input format and implementation.

All 4,280 processes returned the expected integer. The Python controls used CPython 3.13.18 and 3.15.3. Both passes used the same compiled executables on one Apple Silicon Mac. Each median uses five interleaved launches. The second pass reverses both orders. The clock includes process startup, reading the prepared data, calculation, output capture and exit. Compilation, installation, preparation and verification are separate. The operating system may retain files and bytecode between invocations.

## Sums of medians

Each ratio is the sum of the rival’s job medians divided by that for A. Above one favors A. The last two columns give the least and greatest ratio among individual jobs.

| Pass | Group | Jobs | Rival | A ms | Rival ms | Ratio | A wins | Ties | Losses | Low | High |
| ---: | --- | ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | reserved | 72 | P | 787.67 | 3697.66 | 4.694× | 72 | 0 | 0 | 2.738× | 6.116× |
| 1 | reserved | 72 | D | 787.67 | 12834.84 | 16.295× | 72 | 0 | 0 | 3.191× | 147.427× |
| 1 | reserved | 72 | B | 787.67 | 812.00 | 1.031× | 39 | 0 | 33 | 0.704× | 1.674× |
| 1 | short | 24 | P | 233.45 | 1152.10 | 4.935× | 24 | 0 | 0 | 4.249× | 5.568× |
| 1 | short | 24 | D | 233.45 | 1043.17 | 4.469× | 24 | 0 | 0 | 3.929× | 5.140× |
| 1 | short | 24 | B | 233.45 | 236.14 | 1.012× | 13 | 0 | 11 | 0.858× | 1.244× |
| 1 | middle | 24 | P | 249.22 | 1182.91 | 4.746× | 24 | 0 | 0 | 2.738× | 6.116× |
| 1 | middle | 24 | D | 249.22 | 1243.26 | 4.989× | 24 | 0 | 0 | 3.191× | 7.723× |
| 1 | middle | 24 | B | 249.22 | 257.63 | 1.034× | 12 | 0 | 12 | 0.709× | 1.509× |
| 1 | large | 24 | P | 305.00 | 1362.64 | 4.468× | 24 | 0 | 0 | 3.227× | 5.921× |
| 1 | large | 24 | D | 305.00 | 10548.41 | 34.585× | 24 | 0 | 0 | 4.386× | 147.427× |
| 1 | large | 24 | B | 305.00 | 318.23 | 1.043× | 14 | 0 | 10 | 0.704× | 1.674× |
| 1 | documents | 24 | P | 320.54 | 1470.02 | 4.586× | 24 | 0 | 0 | 2.816× | 7.120× |
| 1 | documents | 24 | D | 320.54 | 10966.63 | 34.213× | 24 | 0 | 0 | 14.781× | 103.136× |
| 1 | documents | 24 | B | 320.54 | 320.74 | 1.001× | 13 | 0 | 11 | 0.685× | 1.621× |
| 1 | documents | 24 | X | 320.54 | 331.58 | 1.034× | 11 | 0 | 13 | 0.615× | 1.582× |
| 1 | control | 4 | P | 44.73 | 209.68 | 4.688× | 4 | 0 | 0 | 3.856× | 5.565× |
| 1 | control | 4 | D | 44.73 | 5357.72 | 119.780× | 4 | 0 | 0 | 4.555× | 331.887× |
| 1 | control | 4 | B | 44.73 | 48.48 | 1.084× | 3 | 0 | 1 | 0.932× | 1.249× |
| 1 | control | 4 | X | 44.73 | 45.19 | 1.010× | 3 | 0 | 1 | 0.892× | 1.080× |
| 2 | reserved | 72 | P | 877.25 | 3424.64 | 3.904× | 72 | 0 | 0 | 2.542× | 5.160× |
| 2 | reserved | 72 | D | 877.25 | 10582.19 | 12.063× | 72 | 0 | 0 | 3.059× | 103.347× |
| 2 | reserved | 72 | B | 877.25 | 833.02 | 0.950× | 29 | 0 | 43 | 0.666× | 1.246× |
| 2 | short | 24 | P | 263.97 | 1091.88 | 4.136× | 24 | 0 | 0 | 3.307× | 4.969× |
| 2 | short | 24 | D | 263.97 | 1017.38 | 3.854× | 24 | 0 | 0 | 3.141× | 4.763× |
| 2 | short | 24 | B | 263.97 | 255.43 | 0.968× | 8 | 0 | 16 | 0.755× | 1.144× |
| 2 | middle | 24 | P | 267.20 | 1091.01 | 4.083× | 24 | 0 | 0 | 3.051× | 5.160× |
| 2 | middle | 24 | D | 267.20 | 1138.46 | 4.261× | 24 | 0 | 0 | 3.059× | 5.797× |
| 2 | middle | 24 | B | 267.20 | 259.51 | 0.971× | 12 | 0 | 12 | 0.706× | 1.230× |
| 2 | large | 24 | P | 346.08 | 1241.75 | 3.588× | 24 | 0 | 0 | 2.542× | 4.734× |
| 2 | large | 24 | D | 346.08 | 8426.35 | 24.348× | 24 | 0 | 0 | 3.962× | 103.347× |
| 2 | large | 24 | B | 346.08 | 318.08 | 0.919× | 9 | 0 | 15 | 0.666× | 1.246× |
| 2 | documents | 24 | P | 338.29 | 1319.48 | 3.900× | 24 | 0 | 0 | 2.607× | 7.004× |
| 2 | documents | 24 | D | 338.29 | 8833.09 | 26.111× | 24 | 0 | 0 | 12.335× | 70.216× |
| 2 | documents | 24 | B | 338.29 | 350.84 | 1.037× | 14 | 0 | 10 | 0.697× | 1.794× |
| 2 | documents | 24 | X | 338.29 | 364.06 | 1.076× | 17 | 0 | 7 | 0.673× | 1.834× |
| 2 | control | 4 | P | 48.66 | 183.88 | 3.779× | 4 | 0 | 0 | 2.545× | 4.674× |
| 2 | control | 4 | D | 48.66 | 4751.72 | 97.652× | 4 | 0 | 0 | 4.197× | 220.140× |
| 2 | control | 4 | B | 48.66 | 46.30 | 0.952× | 1 | 0 | 3 | 0.712× | 1.339× |
| 2 | control | 4 | X | 48.66 | 44.54 | 0.915× | 1 | 0 | 3 | 0.753× | 1.130× |

## Predefined targets

A consistent gain needs a ratio of at least two in every relevant group in each pass, with no job individually more than 10% slower.

* Against P, A passed the overall rule. The short, middle and large groups passed, passed and passed their separate tests.
* Against D, A passed the overall rule. The short, middle and large groups passed, passed and passed their separate tests.
* Against B, A missed the overall rule. The short, middle and large groups missed, missed and missed their separate tests.
* Against X, A missed on documents and missed on the four independent tables.

## Fixed-width refusals in the 100 jobs

One extra correctness run outside the clock used all 24 engines for every job. The measurements above use actual combined commands including any fallback. The first three columns partition the 72 reserved jobs.

| Method | Short | Middle | Large | Documents | Four lists |
| --- | ---: | ---: | ---: | ---: | ---: |
| BJ | 0 | 0 | 0 | 0 | 0 |
| BO | 0 | 0 | 0 | 0 | 0 |
| BP | 0 | 0 | 0 | 0 | 0 |
| BQ | 0 | 0 | 0 | 0 | 0 |
| BT | 0 | 0 | 0 | 0 | 0 |
| BU | 0 | 0 | 0 | 0 | 0 |
| BW | 0 | 0 | 0 | 0 | 0 |
| BY | 0 | 0 | 0 | 0 | 0 |
| CI | 0 | 0 | 0 | 0 | 0 |
| CJ | 0 | 0 | 0 | 0 | 0 |
| CO | 0 | 0 | 0 | 0 | 0 |
| CR | 0 | 0 | 0 | 0 | 0 |

## Executable fingerprints

* A used SHA-256 `57b83ce48af10b26542579049079ade28901f619474b20ca8244047d5ad9eb6f`.
* B and X used SHA-256 `1d9bced480ac0a79690e22d7faed85e46956b218a0877c941cd53130edf54e8c`.

## Pass 1 medians in milliseconds

Positions counts possible tuples before any filters. It does not count operations executed by A.

| Set | Task | Size | Rows | Positions | A | P | D | B | X |
| --- | --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| new | [D](new/D/README.md) | short | 4 × 4 | 16 | 8.968 | 44.274 | 41.494 | 8.687 | — |
| new | [G](new/G/README.md) | short | 4 × 4 × 4 | 64 | 10.403 | 48.976 | 44.219 | 8.937 | — |
| new | [R](new/R/README.md) | short | 4 × 4 × 4 × 4 | 256 | 10.108 | 49.919 | 44.127 | 12.383 | — |
| new | [V](new/V/README.md) | short | 4 × 4 | 16 | 10.183 | 46.895 | 45.904 | 10.517 | — |
| new | [AA](new/AA/README.md) | short | 4 × 4 × 4 | 64 | 9.238 | 47.347 | 47.483 | 9.971 | — |
| new | [AE](new/AE/README.md) | short | 4 × 4 × 4 × 4 | 256 | 8.948 | 45.545 | 41.967 | 10.212 | — |
| new | [AM](new/AM/README.md) | short | 4 × 4 | 16 | 10.012 | 50.787 | 41.334 | 8.849 | — |
| new | [AN](new/AN/README.md) | short | 4 × 4 × 4 | 64 | 9.081 | 46.645 | 41.573 | 10.406 | — |
| new | [AS](new/AS/README.md) | short | 4 × 4 × 4 × 4 | 256 | 8.127 | 42.542 | 39.065 | 8.355 | — |
| new | [AY](new/AY/README.md) | short | 4 × 4 | 16 | 10.999 | 46.729 | 43.212 | 10.417 | — |
| new | [BD](new/BD/README.md) | short | 4 × 4 × 4 | 64 | 9.292 | 51.422 | 47.454 | 11.556 | — |
| new | [BH](new/BH/README.md) | short | 4 × 4 × 4 × 4 | 256 | 9.567 | 46.903 | 42.353 | 10.333 | — |
| new | [BJ](new/BJ/README.md) | short | 4 × 4 | 16 | 8.765 | 48.801 | 43.703 | 9.246 | — |
| new | [BO](new/BO/README.md) | short | 4 × 4 × 4 | 64 | 9.689 | 45.343 | 42.418 | 8.959 | — |
| new | [BP](new/BP/README.md) | short | 4 × 4 × 4 × 4 | 256 | 10.333 | 49.538 | 43.968 | 11.663 | — |
| new | [BQ](new/BQ/README.md) | short | 4 × 4 | 16 | 10.712 | 50.532 | 46.963 | 10.846 | — |
| new | [BT](new/BT/README.md) | short | 4 × 4 × 4 | 64 | 10.980 | 50.256 | 46.346 | 9.668 | — |
| new | [BU](new/BU/README.md) | short | 4 × 4 × 4 × 4 | 256 | 9.265 | 49.062 | 41.026 | 8.724 | — |
| new | [BW](new/BW/README.md) | short | 4 × 4 | 16 | 9.559 | 44.167 | 40.671 | 9.153 | — |
| new | [BY](new/BY/README.md) | short | 4 × 4 × 4 | 64 | 10.339 | 51.793 | 47.296 | 8.872 | — |
| new | [CI](new/CI/README.md) | short | 4 × 4 × 4 × 4 | 256 | 9.931 | 47.997 | 43.601 | 10.078 | — |
| new | [CJ](new/CJ/README.md) | short | 4 × 4 | 16 | 9.715 | 52.146 | 42.744 | 9.358 | — |
| new | [CO](new/CO/README.md) | short | 4 × 4 × 4 | 64 | 10.234 | 46.252 | 41.344 | 9.738 | — |
| new | [CR](new/CR/README.md) | short | 4 × 4 × 4 × 4 | 256 | 8.998 | 48.232 | 42.903 | 9.213 | — |
| new | [D](new/D/README.md) | middle | 512 × 512 | 262,144 | 9.076 | 49.682 | 70.092 | 9.033 | — |
| new | [G](new/G/README.md) | middle | 64 × 64 × 64 | 262,144 | 10.953 | 51.389 | 71.893 | 12.042 | — |
| new | [R](new/R/README.md) | middle | 20 × 20 × 20 × 20 | 160,000 | 18.995 | 52.013 | 60.607 | 16.947 | — |
| new | [V](new/V/README.md) | middle | 512 × 512 | 262,144 | 10.090 | 46.287 | 48.824 | 9.705 | — |
| new | [AA](new/AA/README.md) | middle | 64 × 64 × 64 | 262,144 | 9.761 | 49.036 | 42.475 | 9.211 | — |
| new | [AE](new/AE/README.md) | middle | 20 × 20 × 20 × 20 | 160,000 | 9.292 | 46.612 | 44.067 | 9.113 | — |
| new | [AM](new/AM/README.md) | middle | 512 × 512 | 262,144 | 10.105 | 49.281 | 62.903 | 10.534 | — |
| new | [AN](new/AN/README.md) | middle | 64 × 64 × 64 | 262,144 | 9.512 | 53.212 | 46.351 | 11.205 | — |
| new | [AS](new/AS/README.md) | middle | 20 × 20 × 20 × 20 | 160,000 | 8.784 | 46.347 | 40.796 | 9.694 | — |
| new | [AY](new/AY/README.md) | middle | 512 × 512 | 262,144 | 13.646 | 51.552 | 71.680 | 9.675 | — |
| new | [BD](new/BD/README.md) | middle | 64 × 64 × 64 | 262,144 | 9.876 | 51.006 | 47.502 | 9.753 | — |
| new | [BH](new/BH/README.md) | middle | 20 × 20 × 20 × 20 | 160,000 | 8.648 | 47.177 | 42.859 | 8.374 | — |
| new | [BJ](new/BJ/README.md) | middle | 512 × 512 | 262,144 | 9.901 | 49.969 | 60.272 | 11.361 | — |
| new | [BO](new/BO/README.md) | middle | 64 × 64 × 64 | 262,144 | 8.789 | 50.971 | 49.726 | 13.258 | — |
| new | [BP](new/BP/README.md) | middle | 20 × 20 × 20 × 20 | 160,000 | 8.993 | 42.124 | 41.411 | 9.071 | — |
| new | [BQ](new/BQ/README.md) | middle | 512 × 512 | 262,144 | 11.085 | 49.782 | 57.584 | 10.900 | — |
| new | [BT](new/BT/README.md) | middle | 64 × 64 × 64 | 262,144 | 9.411 | 49.370 | 45.896 | 9.588 | — |
| new | [BU](new/BU/README.md) | middle | 20 × 20 × 20 × 20 | 160,000 | 8.448 | 51.669 | 52.193 | 11.027 | — |
| new | [BW](new/BW/README.md) | middle | 512 × 512 | 262,144 | 9.858 | 48.163 | 47.491 | 9.758 | — |
| new | [BY](new/BY/README.md) | middle | 64 × 64 × 64 | 262,144 | 10.694 | 48.330 | 45.517 | 10.264 | — |
| new | [CI](new/CI/README.md) | middle | 20 × 20 × 20 × 20 | 160,000 | 9.917 | 47.166 | 51.630 | 10.662 | — |
| new | [CJ](new/CJ/README.md) | middle | 512 × 512 | 262,144 | 11.277 | 51.153 | 48.868 | 11.274 | — |
| new | [CO](new/CO/README.md) | middle | 64 × 64 × 64 | 262,144 | 9.719 | 50.989 | 46.761 | 10.819 | — |
| new | [CR](new/CR/README.md) | middle | 20 × 20 × 20 × 20 | 160,000 | 12.390 | 49.631 | 45.865 | 14.361 | — |
| new | [D](new/D/README.md) | large | 4096 × 4096 | 16,777,216 | 14.539 | 65.704 | 1283.999 | 13.851 | — |
| new | [G](new/G/README.md) | large | 240 × 240 × 240 | 13,824,000 | 9.777 | 55.152 | 1441.346 | 12.149 | — |
| new | [R](new/R/README.md) | large | 56 × 56 × 56 × 56 | 9,834,496 | 13.407 | 57.261 | 998.546 | 13.019 | — |
| new | [V](new/V/README.md) | large | 4096 × 4096 | 16,777,216 | 16.392 | 67.704 | 393.669 | 13.152 | — |
| new | [AA](new/AA/README.md) | large | 240 × 240 × 240 | 13,824,000 | 9.597 | 46.361 | 46.212 | 10.163 | — |
| new | [AE](new/AE/README.md) | large | 56 × 56 × 56 × 56 | 9,834,496 | 8.951 | 52.995 | 47.632 | 11.520 | — |
| new | [AM](new/AM/README.md) | large | 4096 × 4096 | 16,777,216 | 15.175 | 71.494 | 964.310 | 12.797 | — |
| new | [AN](new/AN/README.md) | large | 240 × 240 × 240 | 13,824,000 | 10.190 | 48.436 | 55.094 | 10.541 | — |
| new | [AS](new/AS/README.md) | large | 56 × 56 × 56 × 56 | 9,834,496 | 10.667 | 57.755 | 227.330 | 12.392 | — |
| new | [AY](new/AY/README.md) | large | 4096 × 4096 | 16,777,216 | 13.803 | 66.363 | 1627.291 | 23.105 | — |
| new | [BD](new/BD/README.md) | large | 240 × 240 × 240 | 13,824,000 | 10.739 | 53.136 | 68.013 | 11.685 | — |
| new | [BH](new/BH/README.md) | large | 56 × 56 × 56 × 56 | 9,834,496 | 10.803 | 48.325 | 73.316 | 8.846 | — |
| new | [BJ](new/BJ/README.md) | large | 4096 × 4096 | 16,777,216 | 15.546 | 62.463 | 778.298 | 17.220 | — |
| new | [BO](new/BO/README.md) | large | 240 × 240 × 240 | 13,824,000 | 13.178 | 51.359 | 97.033 | 13.297 | — |
| new | [BP](new/BP/README.md) | large | 56 × 56 × 56 × 56 | 9,834,496 | 11.005 | 51.675 | 63.256 | 10.729 | — |
| new | [BQ](new/BQ/README.md) | large | 4096 × 4096 | 16,777,216 | 13.462 | 63.711 | 761.389 | 14.940 | — |
| new | [BT](new/BT/README.md) | large | 240 × 240 × 240 | 13,824,000 | 18.072 | 64.465 | 211.759 | 13.417 | — |
| new | [BU](new/BU/README.md) | large | 56 × 56 × 56 × 56 | 9,834,496 | 16.542 | 53.379 | 277.939 | 15.575 | — |
| new | [BW](new/BW/README.md) | large | 4096 × 4096 | 16,777,216 | 16.719 | 62.751 | 367.023 | 11.766 | — |
| new | [BY](new/BY/README.md) | large | 240 × 240 × 240 | 13,824,000 | 9.504 | 49.525 | 48.750 | 10.911 | — |
| new | [CI](new/CI/README.md) | large | 56 × 56 × 56 × 56 | 9,834,496 | 9.517 | 49.157 | 296.689 | 13.605 | — |
| new | [CJ](new/CJ/README.md) | large | 4096 × 4096 | 16,777,216 | 15.515 | 62.576 | 318.001 | 21.446 | — |
| new | [CO](new/CO/README.md) | large | 240 × 240 × 240 | 13,824,000 | 10.771 | 49.784 | 47.238 | 11.146 | — |
| new | [CR](new/CR/README.md) | large | 56 × 56 × 56 × 56 | 9,834,496 | 11.135 | 51.114 | 54.278 | 10.955 | — |
| corpus | [D](../sum-query/corpus/D/README.md) | documents | 2756 × 3952 | 10,891,712 | 11.920 | 54.251 | 408.304 | 9.221 | 10.900 |
| corpus | [G](../sum-query/corpus/G/README.md) | documents | 3439 × 3439 | 11,826,721 | 11.828 | 60.300 | 269.893 | 11.649 | 10.445 |
| corpus | [R](../sum-query/corpus/R/README.md) | documents | 3439 × 3439 | 11,826,721 | 14.383 | 60.857 | 876.922 | 11.253 | 15.315 |
| corpus | [V](../sum-query/corpus/V/README.md) | documents | 3439 × 3439 | 11,826,721 | 14.304 | 65.176 | 273.892 | 13.981 | 21.332 |
| corpus | [AA](../sum-query/corpus/AA/README.md) | documents | 3439 × 3439 | 11,826,721 | 14.520 | 54.296 | 235.930 | 15.482 | 13.157 |
| corpus | [AE](../sum-query/corpus/AE/README.md) | documents | 3952 × 3952 | 15,618,304 | 21.874 | 61.594 | 374.657 | 15.867 | 14.396 |
| corpus | [AM](../sum-query/corpus/AM/README.md) | documents | 3439 × 3439 | 11,826,721 | 12.726 | 64.034 | 482.918 | 14.106 | 20.134 |
| corpus | [AN](../sum-query/corpus/AN/README.md) | documents | 3439 × 3439 | 11,826,721 | 12.536 | 69.794 | 405.499 | 15.044 | 11.418 |
| corpus | [AS](../sum-query/corpus/AS/README.md) | documents | 3439 × 3439 | 11,826,721 | 14.507 | 70.721 | 450.810 | 9.939 | 14.308 |
| corpus | [AY](../sum-query/corpus/AY/README.md) | documents | 3439 × 3439 | 11,826,721 | 16.612 | 62.904 | 245.539 | 13.220 | 15.990 |
| corpus | [BD](../sum-query/corpus/BD/README.md) | documents | 3952 × 3952 | 15,618,304 | 14.381 | 56.613 | 383.305 | 13.607 | 13.982 |
| corpus | [BH](../sum-query/corpus/BH/README.md) | documents | 3439 × 3439 | 11,826,721 | 9.418 | 58.535 | 438.941 | 14.130 | 13.034 |
| corpus | [BJ](../sum-query/corpus/BJ/README.md) | documents | 3439 × 3439 | 11,826,721 | 11.352 | 55.613 | 980.113 | 10.105 | 10.580 |
| corpus | [BO](../sum-query/corpus/BO/README.md) | documents | 2756 × 3439 | 9,477,884 | 11.801 | 59.965 | 198.490 | 13.078 | 13.580 |
| corpus | [BP](../sum-query/corpus/BP/README.md) | documents | 3439 × 3439 | 11,826,721 | 10.163 | 53.897 | 493.640 | 11.046 | 11.500 |
| corpus | [BQ](../sum-query/corpus/BQ/README.md) | documents | 3439 × 3439 | 11,826,721 | 9.617 | 68.215 | 278.788 | 14.973 | 12.831 |
| corpus | [BT](../sum-query/corpus/BT/README.md) | documents | 3439 × 3439 | 11,826,721 | 14.432 | 63.080 | 310.758 | 14.525 | 13.719 |
| corpus | [BU](../sum-query/corpus/BU/README.md) | documents | 3439 × 3439 | 11,826,721 | 9.220 | 58.259 | 375.343 | 14.945 | 11.630 |
| corpus | [BW](../sum-query/corpus/BW/README.md) | documents | 3439 × 3439 | 11,826,721 | 14.481 | 62.859 | 1493.498 | 18.042 | 12.604 |
| corpus | [BY](../sum-query/corpus/BY/README.md) | documents | 3952 × 3952 | 15,618,304 | 16.748 | 54.785 | 347.595 | 12.650 | 10.304 |
| corpus | [CI](../sum-query/corpus/CI/README.md) | documents | 3439 × 3439 | 11,826,721 | 9.741 | 69.362 | 444.662 | 12.088 | 13.488 |
| corpus | [CJ](../sum-query/corpus/CJ/README.md) | documents | 2756 × 3439 | 9,477,884 | 13.823 | 57.028 | 675.934 | 14.420 | 17.066 |
| corpus | [CO](../sum-query/corpus/CO/README.md) | documents | 3439 × 3439 | 11,826,721 | 13.089 | 63.406 | 254.480 | 13.974 | 18.043 |
| corpus | [CR](../sum-query/corpus/CR/README.md) | documents | 3439 × 3439 | 11,826,721 | 17.065 | 64.480 | 266.721 | 13.395 | 11.823 |
| control | [independent](../sum-query/control.py) | 1 | 1 × 1 × 1 × 1 | 1 | 8.905 | 44.802 | 40.565 | 11.124 | 9.618 |
| control | [independent](../sum-query/control.py) | 16 | 16 × 16 × 16 × 16 | 65,536 | 8.644 | 48.105 | 44.716 | 10.555 | 8.950 |
| control | [independent](../sum-query/control.py) | 64 | 64 × 64 × 64 × 64 | 16,777,216 | 14.094 | 54.353 | 929.358 | 13.130 | 12.575 |
| control | [independent](../sum-query/control.py) | 96 | 96 × 96 × 96 × 96 | 84,934,656 | 13.086 | 62.423 | 4343.077 | 13.666 | 14.046 |

## Pass 2 medians in milliseconds

Positions counts possible tuples before any filters. It does not count operations executed by A.

| Set | Task | Size | Rows | Positions | A | P | D | B | X |
| --- | --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| new | [D](new/D/README.md) | short | 4 × 4 | 16 | 12.519 | 44.980 | 39.327 | 13.740 | — |
| new | [G](new/G/README.md) | short | 4 × 4 × 4 | 64 | 9.338 | 40.640 | 39.184 | 9.061 | — |
| new | [R](new/R/README.md) | short | 4 × 4 × 4 × 4 | 256 | 10.411 | 47.670 | 41.575 | 10.552 | — |
| new | [V](new/V/README.md) | short | 4 × 4 | 16 | 10.981 | 45.715 | 43.599 | 10.817 | — |
| new | [AA](new/AA/README.md) | short | 4 × 4 × 4 | 64 | 10.547 | 47.599 | 47.774 | 8.664 | — |
| new | [AE](new/AE/README.md) | short | 4 × 4 × 4 × 4 | 256 | 12.187 | 47.270 | 42.135 | 11.210 | — |
| new | [AM](new/AM/README.md) | short | 4 × 4 | 16 | 12.546 | 44.973 | 39.482 | 12.797 | — |
| new | [AN](new/AN/README.md) | short | 4 × 4 × 4 | 64 | 12.199 | 42.423 | 42.941 | 11.082 | — |
| new | [AS](new/AS/README.md) | short | 4 × 4 × 4 × 4 | 256 | 13.304 | 57.459 | 51.161 | 14.600 | — |
| new | [AY](new/AY/README.md) | short | 4 × 4 | 16 | 13.942 | 46.105 | 46.509 | 13.343 | — |
| new | [BD](new/BD/README.md) | short | 4 × 4 × 4 | 64 | 10.727 | 42.200 | 41.199 | 10.298 | — |
| new | [BH](new/BH/README.md) | short | 4 × 4 × 4 × 4 | 256 | 9.606 | 45.512 | 39.390 | 9.069 | — |
| new | [BJ](new/BJ/README.md) | short | 4 × 4 | 16 | 10.178 | 42.118 | 42.458 | 9.604 | — |
| new | [BO](new/BO/README.md) | short | 4 × 4 × 4 | 64 | 10.019 | 45.506 | 39.868 | 10.076 | — |
| new | [BP](new/BP/README.md) | short | 4 × 4 × 4 × 4 | 256 | 11.377 | 48.018 | 43.414 | 10.329 | — |
| new | [BQ](new/BQ/README.md) | short | 4 × 4 | 16 | 11.264 | 42.025 | 41.110 | 10.218 | — |
| new | [BT](new/BT/README.md) | short | 4 × 4 × 4 | 64 | 10.355 | 47.185 | 38.948 | 9.432 | — |
| new | [BU](new/BU/README.md) | short | 4 × 4 × 4 × 4 | 256 | 9.557 | 43.752 | 39.363 | 9.119 | — |
| new | [BW](new/BW/README.md) | short | 4 × 4 | 16 | 8.489 | 42.180 | 40.431 | 9.298 | — |
| new | [BY](new/BY/README.md) | short | 4 × 4 × 4 | 64 | 10.155 | 46.907 | 44.790 | 11.619 | — |
| new | [CI](new/CI/README.md) | short | 4 × 4 × 4 × 4 | 256 | 9.735 | 45.902 | 43.121 | 10.785 | — |
| new | [CJ](new/CJ/README.md) | short | 4 × 4 | 16 | 12.173 | 44.526 | 40.234 | 11.311 | — |
| new | [CO](new/CO/README.md) | short | 4 × 4 × 4 | 64 | 10.539 | 43.108 | 46.303 | 9.474 | — |
| new | [CR](new/CR/README.md) | short | 4 × 4 × 4 × 4 | 256 | 11.828 | 48.105 | 43.059 | 8.929 | — |
| new | [D](new/D/README.md) | middle | 512 × 512 | 262,144 | 11.065 | 46.098 | 55.249 | 11.593 | — |
| new | [G](new/G/README.md) | middle | 64 × 64 × 64 | 262,144 | 12.645 | 46.107 | 58.936 | 11.889 | — |
| new | [R](new/R/README.md) | middle | 20 × 20 × 20 × 20 | 160,000 | 9.636 | 44.551 | 55.717 | 11.852 | — |
| new | [V](new/V/README.md) | middle | 512 × 512 | 262,144 | 8.724 | 45.014 | 44.681 | 9.152 | — |
| new | [AA](new/AA/README.md) | middle | 64 × 64 × 64 | 262,144 | 10.774 | 47.091 | 43.268 | 11.000 | — |
| new | [AE](new/AE/README.md) | middle | 20 × 20 × 20 × 20 | 160,000 | 11.890 | 47.492 | 43.440 | 12.687 | — |
| new | [AM](new/AM/README.md) | middle | 512 × 512 | 262,144 | 13.444 | 49.365 | 53.467 | 12.158 | — |
| new | [AN](new/AN/README.md) | middle | 64 × 64 × 64 | 262,144 | 10.278 | 40.570 | 38.912 | 9.355 | — |
| new | [AS](new/AS/README.md) | middle | 20 × 20 × 20 × 20 | 160,000 | 9.713 | 42.888 | 43.600 | 11.831 | — |
| new | [AY](new/AY/README.md) | middle | 512 × 512 | 262,144 | 13.833 | 46.587 | 63.313 | 10.483 | — |
| new | [BD](new/BD/README.md) | middle | 64 × 64 × 64 | 262,144 | 9.954 | 45.490 | 42.938 | 10.406 | — |
| new | [BH](new/BH/README.md) | middle | 20 × 20 × 20 × 20 | 160,000 | 10.892 | 46.196 | 41.840 | 9.607 | — |
| new | [BJ](new/BJ/README.md) | middle | 512 × 512 | 262,144 | 10.008 | 41.667 | 49.025 | 10.183 | — |
| new | [BO](new/BO/README.md) | middle | 64 × 64 × 64 | 262,144 | 12.686 | 45.594 | 49.353 | 12.217 | — |
| new | [BP](new/BP/README.md) | middle | 20 × 20 × 20 × 20 | 160,000 | 11.332 | 44.542 | 41.847 | 9.839 | — |
| new | [BQ](new/BQ/README.md) | middle | 512 × 512 | 262,144 | 10.105 | 45.058 | 58.573 | 9.653 | — |
| new | [BT](new/BT/README.md) | middle | 64 × 64 × 64 | 262,144 | 15.108 | 46.096 | 46.213 | 11.650 | — |
| new | [BU](new/BU/README.md) | middle | 20 × 20 × 20 × 20 | 160,000 | 9.358 | 41.854 | 41.215 | 9.321 | — |
| new | [BW](new/BW/README.md) | middle | 512 × 512 | 262,144 | 13.360 | 52.226 | 55.105 | 9.437 | — |
| new | [BY](new/BY/README.md) | middle | 64 × 64 × 64 | 262,144 | 10.304 | 43.316 | 41.096 | 10.862 | — |
| new | [CI](new/CI/README.md) | middle | 20 × 20 × 20 × 20 | 160,000 | 10.872 | 46.067 | 47.531 | 12.429 | — |
| new | [CJ](new/CJ/README.md) | middle | 512 × 512 | 262,144 | 8.732 | 41.298 | 40.769 | 10.411 | — |
| new | [CO](new/CO/README.md) | middle | 64 × 64 × 64 | 262,144 | 10.727 | 45.589 | 42.060 | 11.823 | — |
| new | [CR](new/CR/README.md) | middle | 20 × 20 × 20 × 20 | 160,000 | 11.758 | 50.253 | 40.308 | 9.677 | — |
| new | [D](new/D/README.md) | large | 4096 × 4096 | 16,777,216 | 16.218 | 50.543 | 1045.440 | 15.062 | — |
| new | [G](new/G/README.md) | large | 240 × 240 × 240 | 13,824,000 | 19.117 | 50.236 | 1147.810 | 13.425 | — |
| new | [R](new/R/README.md) | large | 56 × 56 × 56 × 56 | 9,834,496 | 21.160 | 53.782 | 805.922 | 14.098 | — |
| new | [V](new/V/README.md) | large | 4096 × 4096 | 16,777,216 | 14.929 | 66.042 | 282.484 | 14.545 | — |
| new | [AA](new/AA/README.md) | large | 240 × 240 × 240 | 13,824,000 | 11.997 | 45.622 | 47.534 | 10.999 | — |
| new | [AE](new/AE/README.md) | large | 56 × 56 × 56 × 56 | 9,834,496 | 11.680 | 47.063 | 46.279 | 11.592 | — |
| new | [AM](new/AM/README.md) | large | 4096 × 4096 | 16,777,216 | 21.205 | 55.112 | 692.295 | 14.959 | — |
| new | [AN](new/AN/README.md) | large | 240 × 240 × 240 | 13,824,000 | 10.219 | 45.923 | 48.027 | 10.353 | — |
| new | [AS](new/AS/README.md) | large | 56 × 56 × 56 × 56 | 9,834,496 | 16.226 | 55.704 | 170.202 | 11.461 | — |
| new | [AY](new/AY/README.md) | large | 4096 × 4096 | 16,777,216 | 12.512 | 54.478 | 1293.033 | 14.580 | — |
| new | [BD](new/BD/README.md) | large | 240 × 240 × 240 | 13,824,000 | 13.468 | 52.268 | 65.697 | 12.588 | — |
| new | [BH](new/BH/README.md) | large | 56 × 56 × 56 × 56 | 9,834,496 | 10.900 | 51.603 | 63.454 | 12.936 | — |
| new | [BJ](new/BJ/README.md) | large | 4096 × 4096 | 16,777,216 | 15.811 | 57.944 | 614.773 | 15.985 | — |
| new | [BO](new/BO/README.md) | large | 240 × 240 × 240 | 13,824,000 | 12.825 | 49.649 | 87.994 | 12.982 | — |
| new | [BP](new/BP/README.md) | large | 56 × 56 × 56 × 56 | 9,834,496 | 12.534 | 43.868 | 56.058 | 10.952 | — |
| new | [BQ](new/BQ/README.md) | large | 4096 × 4096 | 16,777,216 | 15.428 | 56.852 | 613.305 | 15.925 | — |
| new | [BT](new/BT/README.md) | large | 240 × 240 × 240 | 13,824,000 | 13.699 | 47.608 | 160.524 | 17.074 | — |
| new | [BU](new/BU/README.md) | large | 56 × 56 × 56 × 56 | 9,834,496 | 15.206 | 56.113 | 246.810 | 13.128 | — |
| new | [BW](new/BW/README.md) | large | 4096 × 4096 | 16,777,216 | 14.407 | 51.889 | 288.230 | 15.686 | — |
| new | [BY](new/BY/README.md) | large | 240 × 240 × 240 | 13,824,000 | 11.200 | 42.202 | 46.482 | 11.769 | — |
| new | [CI](new/CI/README.md) | large | 56 × 56 × 56 × 56 | 9,834,496 | 14.536 | 50.367 | 228.209 | 13.764 | — |
| new | [CJ](new/CJ/README.md) | large | 4096 × 4096 | 16,777,216 | 17.121 | 61.505 | 275.487 | 13.400 | — |
| new | [CO](new/CO/README.md) | large | 240 × 240 × 240 | 13,824,000 | 11.743 | 46.417 | 47.165 | 10.819 | — |
| new | [CR](new/CR/README.md) | large | 56 × 56 × 56 × 56 | 9,834,496 | 11.935 | 48.956 | 53.138 | 9.995 | — |
| corpus | [D](../sum-query/corpus/D/README.md) | documents | 2756 × 3952 | 10,891,712 | 13.589 | 51.592 | 347.813 | 14.339 | 19.061 |
| corpus | [G](../sum-query/corpus/G/README.md) | documents | 3439 × 3439 | 11,826,721 | 13.606 | 55.767 | 205.780 | 13.013 | 15.878 |
| corpus | [R](../sum-query/corpus/R/README.md) | documents | 3439 × 3439 | 11,826,721 | 14.456 | 52.630 | 758.441 | 14.930 | 11.356 |
| corpus | [V](../sum-query/corpus/V/README.md) | documents | 3439 × 3439 | 11,826,721 | 17.288 | 60.238 | 213.249 | 12.041 | 12.995 |
| corpus | [AA](../sum-query/corpus/AA/README.md) | documents | 3439 × 3439 | 11,826,721 | 8.702 | 60.948 | 202.951 | 13.112 | 9.867 |
| corpus | [AE](../sum-query/corpus/AE/README.md) | documents | 3952 × 3952 | 15,618,304 | 15.306 | 61.232 | 268.374 | 19.335 | 15.364 |
| corpus | [AM](../sum-query/corpus/AM/README.md) | documents | 3439 × 3439 | 11,826,721 | 20.260 | 56.743 | 386.535 | 14.790 | 14.520 |
| corpus | [AN](../sum-query/corpus/AN/README.md) | documents | 3439 × 3439 | 11,826,721 | 18.316 | 47.750 | 325.230 | 15.315 | 12.334 |
| corpus | [AS](../sum-query/corpus/AS/README.md) | documents | 3439 × 3439 | 11,826,721 | 11.355 | 56.710 | 412.124 | 20.368 | 16.584 |
| corpus | [AY](../sum-query/corpus/AY/README.md) | documents | 3439 × 3439 | 11,826,721 | 14.440 | 52.116 | 215.730 | 16.129 | 14.633 |
| corpus | [BD](../sum-query/corpus/BD/README.md) | documents | 3952 × 3952 | 15,618,304 | 10.881 | 48.013 | 271.289 | 10.645 | 11.929 |
| corpus | [BH](../sum-query/corpus/BH/README.md) | documents | 3439 × 3439 | 11,826,721 | 13.504 | 54.283 | 370.390 | 14.611 | 14.598 |
| corpus | [BJ](../sum-query/corpus/BJ/README.md) | documents | 3439 × 3439 | 11,826,721 | 15.663 | 53.954 | 844.733 | 13.969 | 16.341 |
| corpus | [BO](../sum-query/corpus/BO/README.md) | documents | 2756 × 3439 | 9,477,884 | 11.425 | 52.363 | 168.981 | 14.849 | 12.928 |
| corpus | [BP](../sum-query/corpus/BP/README.md) | documents | 3439 × 3439 | 11,826,721 | 9.105 | 57.365 | 431.047 | 14.866 | 9.428 |
| corpus | [BQ](../sum-query/corpus/BQ/README.md) | documents | 3439 × 3439 | 11,826,721 | 14.272 | 54.484 | 202.602 | 14.893 | 20.526 |
| corpus | [BT](../sum-query/corpus/BT/README.md) | documents | 3439 × 3439 | 11,826,721 | 16.288 | 55.832 | 231.743 | 11.951 | 11.140 |
| corpus | [BU](../sum-query/corpus/BU/README.md) | documents | 3439 × 3439 | 11,826,721 | 13.070 | 50.493 | 296.498 | 15.436 | 21.955 |
| corpus | [BW](../sum-query/corpus/BW/README.md) | documents | 3439 × 3439 | 11,826,721 | 16.035 | 58.875 | 1125.879 | 14.589 | 23.316 |
| corpus | [BY](../sum-query/corpus/BY/README.md) | documents | 3952 × 3952 | 15,618,304 | 14.734 | 54.953 | 276.828 | 13.669 | 14.756 |
| corpus | [CI](../sum-query/corpus/CI/README.md) | documents | 3439 × 3439 | 11,826,721 | 17.037 | 55.151 | 343.683 | 17.935 | 19.570 |
| corpus | [CJ](../sum-query/corpus/CJ/README.md) | documents | 2756 × 3439 | 9,477,884 | 13.511 | 54.540 | 525.656 | 12.228 | 11.250 |
| corpus | [CO](../sum-query/corpus/CO/README.md) | documents | 3439 × 3439 | 11,826,721 | 14.184 | 60.848 | 203.369 | 14.718 | 13.089 |
| corpus | [CR](../sum-query/corpus/CR/README.md) | documents | 3439 × 3439 | 11,826,721 | 11.261 | 52.597 | 204.171 | 13.106 | 20.649 |
| control | [independent](../sum-query/control.py) | 1 | 1 × 1 × 1 × 1 | 1 | 8.902 | 39.008 | 38.550 | 8.654 | 8.421 |
| control | [independent](../sum-query/control.py) | 16 | 16 × 16 × 16 × 16 | 65,536 | 10.425 | 45.273 | 43.752 | 9.428 | 9.621 |
| control | [independent](../sum-query/control.py) | 64 | 64 × 64 × 64 × 64 | 16,777,216 | 11.723 | 54.789 | 792.758 | 15.692 | 13.243 |
| control | [independent](../sum-query/control.py) | 96 | 96 × 96 × 96 × 96 | 84,934,656 | 17.610 | 44.813 | 3876.657 | 12.531 | 13.259 |
