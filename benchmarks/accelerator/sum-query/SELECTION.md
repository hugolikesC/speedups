# What the cost of selection changed

[Plan and development results](COMPONENTS.md) · [Fixed methods](parts_confirm.py) · [First pass](measurements/parts-one.jsonl) · [Second pass](measurements/parts-two.jsonl) · [Audit](parts_audit.py)

A beat the previous reducer B on 111 of 120 new calculation jobs on both passes, with a ratio of sums of 1.326× and 1.308×. The selection rule missed the predefined twofold requirement. One fixed scalar solver, F, took 0.982× and 0.980× the aggregate time of selection. This reverses the impression given by counting the individual wins alone.

All six 64-by-64 problems went to a small-job solver and took longer than B on both passes. The worst slowdowns in the 64-row group were 9.28× and 9.32×. Development used three- and four-table formulas, and small products there often meant very few rows in each table. The count cutoff admitted two fairly long tables at its upper limit. All 72 literal Python loops at one, two and four rows per table finished sooner than A on both passes.

On 24 valid new expressions, the existing syntax reader R took 9.494× and 10.269× the total time of the narrow reader P. P met the same target on these expressions. It assumes valid inputs and omits validation. It cannot be substituted as the public gate for arbitrary text.

All 10,560 timed results agreed with the expected answers. The experiment ran on one arm64 Mac using CPython 3.13.18 and 3.15.3 with reversed order. Times are for one call after import, with no application state reused. Parsing and calculation are timed separately. The [whole-command study](RESULTS.md) includes the other costs.

## What each method did

* A counts candidate combinations and chooses one reducer on each call. It receives parsed inputs.
* B uses the previous independent or grouped path on those inputs.
* F always uses the BU scalar reducer. D executes the matching literal Python comprehension.
* P and R parse a valid expression once. Neither evaluates the arithmetic.

The table gives sums of medians over 11 calls per job. The first time is A for calculations or P for parsing. The ratio is the second time divided by the first. Ratios above one favor A or P. The twofold requirement applies to each size and both passes, with no loss over 10%.

| Pass | Rows | Rival | Jobs | First µs | Rival µs | Ratio | Wins | Ties | Losses | Min | Max |
| ---: | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | reader | R | 24 | 123.337 | 1171.001 | 9.494× | 24 | 0 | 0 | 6.511× | 10.815× |
| 1 | all | B | 120 | 26167.077 | 34695.043 | 1.326× | 111 | 0 | 9 | 0.108× | 8.997× |
| 1 | all | F | 120 | 26167.077 | 25707.296 | 0.982× | 91 | 0 | 29 | 0.071× | 14.593× |
| 1 | 1 | B | 24 | 65.123 | 427.915 | 6.571× | 24 | 0 | 0 | 4.981× | 8.997× |
| 1 | 1 | F | 24 | 65.123 | 668.334 | 10.263× | 24 | 0 | 0 | 6.050× | 14.593× |
| 1 | 1 | D | 24 | 65.123 | 20.622 | 0.317× | 0 | 0 | 24 | 0.268× | 0.454× |
| 1 | 2 | B | 24 | 268.915 | 1222.418 | 4.546× | 24 | 0 | 0 | 3.098× | 6.595× |
| 1 | 2 | F | 24 | 268.915 | 859.627 | 3.197× | 24 | 0 | 0 | 2.227× | 4.341× |
| 1 | 2 | D | 24 | 268.915 | 52.583 | 0.196× | 0 | 0 | 24 | 0.130× | 0.306× |
| 1 | 4 | B | 24 | 513.002 | 1376.374 | 2.683× | 24 | 0 | 0 | 1.108× | 5.421× |
| 1 | 4 | F | 24 | 513.002 | 964.462 | 1.880× | 23 | 0 | 1 | 0.767× | 3.342× |
| 1 | 4 | D | 24 | 513.002 | 234.167 | 0.456× | 0 | 0 | 24 | 0.205× | 0.771× |
| 1 | 64 | B | 24 | 4258.371 | 2986.210 | 0.701× | 17 | 0 | 7 | 0.108× | 1.816× |
| 1 | 64 | F | 24 | 4258.371 | 2185.290 | 0.513× | 10 | 0 | 14 | 0.071× | 1.275× |
| 1 | 1024 | B | 24 | 21061.666 | 28682.126 | 1.362× | 22 | 0 | 2 | 0.894× | 2.261× |
| 1 | 1024 | F | 24 | 21061.666 | 21029.583 | 0.998× | 10 | 0 | 14 | 0.972× | 1.027× |
| 2 | reader | R | 24 | 118.168 | 1213.462 | 10.269× | 24 | 0 | 0 | 8.353× | 11.482× |
| 2 | all | B | 120 | 24328.283 | 31812.085 | 1.308× | 111 | 0 | 9 | 0.107× | 8.445× |
| 2 | all | F | 120 | 24328.283 | 23848.753 | 0.980× | 92 | 0 | 28 | 0.071× | 14.391× |
| 2 | 1 | B | 24 | 60.705 | 420.834 | 6.932× | 24 | 0 | 0 | 5.181× | 8.445× |
| 2 | 1 | F | 24 | 60.705 | 628.211 | 10.349× | 24 | 0 | 0 | 6.158× | 14.391× |
| 2 | 1 | D | 24 | 60.705 | 17.371 | 0.286× | 0 | 0 | 24 | 0.250× | 0.375× |
| 2 | 2 | B | 24 | 250.586 | 1173.208 | 4.682× | 24 | 0 | 0 | 3.183× | 6.639× |
| 2 | 2 | F | 24 | 250.586 | 826.082 | 3.297× | 24 | 0 | 0 | 2.268× | 4.326× |
| 2 | 2 | D | 24 | 250.586 | 40.124 | 0.160× | 0 | 0 | 24 | 0.119× | 0.212× |
| 2 | 4 | B | 24 | 487.165 | 1328.419 | 2.727× | 24 | 0 | 0 | 1.170× | 5.742× |
| 2 | 4 | F | 24 | 487.165 | 914.955 | 1.878× | 23 | 0 | 1 | 0.754× | 3.541× |
| 2 | 4 | D | 24 | 487.165 | 170.041 | 0.349× | 0 | 0 | 24 | 0.179× | 0.575× |
| 2 | 64 | B | 24 | 4201.664 | 2904.168 | 0.691× | 17 | 0 | 7 | 0.107× | 1.785× |
| 2 | 64 | F | 24 | 4201.664 | 2165.836 | 0.515× | 12 | 0 | 12 | 0.071× | 1.282× |
| 2 | 1024 | B | 24 | 19328.163 | 25985.456 | 1.344× | 22 | 0 | 2 | 0.901× | 2.081× |
| 2 | 1024 | F | 24 | 19328.163 | 19313.669 | 0.999× | 9 | 0 | 15 | 0.984× | 1.023× |

## Pass 1 in microseconds

| Job | Rows | Tables | Method | A or P | B or R | F | D |
| --- | ---: | ---: | --- | ---: | ---: | ---: | ---: |
| [D](reserved/D/README.md) | reader | 2 | pBW | 2.917 | 26.417 | — | — |
| [G](reserved/G/README.md) | reader | 3 | pBW | 5.000 | 50.125 | — | — |
| [R](reserved/R/README.md) | reader | 4 | pBW | 6.000 | 57.250 | — | — |
| [V](reserved/V/README.md) | reader | 5 | pBW | 6.625 | 60.042 | — | — |
| [AA](reserved/AA/README.md) | reader | 2 | pBW | 4.125 | 39.750 | — | — |
| [AE](reserved/AE/README.md) | reader | 3 | pBW | 4.667 | 46.875 | — | — |
| [AM](reserved/AM/README.md) | reader | 4 | pBW | 5.583 | 51.042 | — | — |
| [AN](reserved/AN/README.md) | reader | 5 | pBW | 5.667 | 61.291 | — | — |
| [AS](reserved/AS/README.md) | reader | 2 | pBW | 5.958 | 38.792 | — | — |
| [AY](reserved/AY/README.md) | reader | 3 | pBW | 5.042 | 49.167 | — | — |
| [BD](reserved/BD/README.md) | reader | 4 | pBW | 5.500 | 57.292 | — | — |
| [BH](reserved/BH/README.md) | reader | 5 | pBW | 6.875 | 69.416 | — | — |
| [BJ](reserved/BJ/README.md) | reader | 2 | pBW | 2.333 | 20.166 | — | — |
| [BO](reserved/BO/README.md) | reader | 3 | pBW | 4.459 | 43.750 | — | — |
| [BP](reserved/BP/README.md) | reader | 4 | pBW | 6.125 | 55.875 | — | — |
| [BQ](reserved/BQ/README.md) | reader | 5 | pBW | 7.584 | 76.250 | — | — |
| [BT](reserved/BT/README.md) | reader | 2 | pBW | 3.667 | 34.833 | — | — |
| [BU](reserved/BU/README.md) | reader | 3 | pBW | 4.250 | 41.833 | — | — |
| [BW](reserved/BW/README.md) | reader | 4 | pBW | 5.083 | 50.209 | — | — |
| [BY](reserved/BY/README.md) | reader | 5 | pBW | 6.542 | 58.167 | — | — |
| [CI](reserved/CI/README.md) | reader | 2 | pBW | 3.250 | 31.125 | — | — |
| [CJ](reserved/CJ/README.md) | reader | 3 | pBW | 4.084 | 38.917 | — | — |
| [CO](reserved/CO/README.md) | reader | 4 | pBW | 5.209 | 48.042 | — | — |
| [CR](reserved/CR/README.md) | reader | 5 | pBW | 6.792 | 64.375 | — | — |
| [D](reserved/D/README.md) | 1 | 2 | tAE | 1.708 | 9.500 | 10.334 | 0.542 |
| [G](reserved/G/README.md) | 1 | 3 | tAE | 3.084 | 17.333 | 29.583 | 0.916 |
| [R](reserved/R/README.md) | 1 | 4 | tAE | 3.208 | 21.833 | 32.500 | 1.041 |
| [V](reserved/V/README.md) | 1 | 5 | tAE | 2.958 | 23.292 | 43.167 | 0.875 |
| [AA](reserved/AA/README.md) | 1 | 2 | tAE | 0.917 | 8.250 | 12.208 | 0.416 |
| [AE](reserved/AE/README.md) | 1 | 3 | tAE | 1.000 | 8.958 | 12.667 | 0.416 |
| [AM](reserved/AM/README.md) | 1 | 4 | tAE | 3.041 | 21.750 | 28.459 | 1.083 |
| [AN](reserved/AN/README.md) | 1 | 5 | tAE | 3.375 | 24.500 | 38.750 | 1.042 |
| [AS](reserved/AS/README.md) | 1 | 2 | tAE | 1.000 | 7.375 | 9.125 | 0.334 |
| [AY](reserved/AY/README.md) | 1 | 3 | tAE | 3.333 | 19.250 | 30.875 | 0.958 |
| [BD](reserved/BD/README.md) | 1 | 4 | tAE | 3.125 | 21.042 | 32.000 | 1.000 |
| [BH](reserved/BH/README.md) | 1 | 5 | tAE | 3.833 | 26.125 | 45.500 | 1.166 |
| [BJ](reserved/BJ/README.md) | 1 | 2 | tAE | 1.625 | 8.500 | 10.125 | 0.459 |
| [BO](reserved/BO/README.md) | 1 | 3 | tAE | 3.000 | 17.333 | 27.083 | 1.000 |
| [BP](reserved/BP/README.md) | 1 | 4 | tAE | 3.708 | 22.958 | 36.416 | 1.125 |
| [BQ](reserved/BQ/README.md) | 1 | 5 | tAE | 4.000 | 27.333 | 53.000 | 1.250 |
| [BT](reserved/BT/README.md) | 1 | 2 | tAE | 2.250 | 11.500 | 18.500 | 0.667 |
| [BU](reserved/BU/README.md) | 1 | 3 | tAE | 2.750 | 15.250 | 23.250 | 0.833 |
| [BW](reserved/BW/README.md) | 1 | 4 | tAE | 2.875 | 18.417 | 31.875 | 0.916 |
| [BY](reserved/BY/README.md) | 1 | 5 | tAE | 3.459 | 24.083 | 36.875 | 1.042 |
| [CI](reserved/CI/README.md) | 1 | 2 | tAE | 2.334 | 11.625 | 16.292 | 0.625 |
| [CJ](reserved/CJ/README.md) | 1 | 3 | tAE | 2.291 | 14.916 | 18.208 | 0.833 |
| [CO](reserved/CO/README.md) | 1 | 4 | tAE | 2.708 | 20.417 | 22.625 | 0.958 |
| [CR](reserved/CR/README.md) | 1 | 5 | tAE | 3.541 | 26.375 | 48.917 | 1.125 |
| [D](reserved/D/README.md) | 2 | 2 | tBD | 5.250 | 21.250 | 13.958 | 0.917 |
| [G](reserved/G/README.md) | 2 | 3 | tBD | 9.333 | 48.750 | 31.875 | 1.750 |
| [R](reserved/R/README.md) | 2 | 4 | tBD | 10.000 | 56.625 | 39.583 | 1.584 |
| [V](reserved/V/README.md) | 2 | 5 | tV | 14.875 | 75.709 | 60.125 | 3.292 |
| [AA](reserved/AA/README.md) | 2 | 2 | tBD | 7.000 | 46.167 | 30.083 | 1.083 |
| [AE](reserved/AE/README.md) | 2 | 3 | tBD | 9.625 | 52.625 | 34.125 | 1.583 |
| [AM](reserved/AM/README.md) | 2 | 4 | tBD | 14.042 | 48.417 | 31.834 | 3.583 |
| [AN](reserved/AN/README.md) | 2 | 5 | tV | 15.667 | 59.667 | 41.917 | 4.792 |
| [AS](reserved/AS/README.md) | 2 | 2 | tBD | 7.375 | 32.166 | 21.500 | 1.125 |
| [AY](reserved/AY/README.md) | 2 | 3 | tBD | 12.459 | 54.542 | 37.667 | 2.917 |
| [BD](reserved/BD/README.md) | 2 | 4 | tBD | 14.916 | 53.458 | 38.792 | 3.208 |
| [BH](reserved/BH/README.md) | 2 | 5 | tV | 14.417 | 76.584 | 55.792 | 1.875 |
| [BJ](reserved/BJ/README.md) | 2 | 2 | tBD | 5.042 | 20.542 | 14.542 | 0.750 |
| [BO](reserved/BO/README.md) | 2 | 3 | tBD | 10.458 | 49.875 | 35.458 | 2.083 |
| [BP](reserved/BP/README.md) | 2 | 4 | tBD | 13.000 | 52.416 | 41.959 | 2.625 |
| [BQ](reserved/BQ/README.md) | 2 | 5 | tV | 15.625 | 88.541 | 67.834 | 2.792 |
| [BT](reserved/BT/README.md) | 2 | 2 | tBD | 7.583 | 34.375 | 20.541 | 1.125 |
| [BU](reserved/BU/README.md) | 2 | 3 | tBD | 8.958 | 41.459 | 28.250 | 1.500 |
| [BW](reserved/BW/README.md) | 2 | 4 | tBD | 12.375 | 61.625 | 40.625 | 2.500 |
| [BY](reserved/BY/README.md) | 2 | 5 | tV | 18.708 | 57.959 | 43.125 | 3.875 |
| [CI](reserved/CI/README.md) | 2 | 2 | tBD | 6.833 | 31.708 | 19.708 | 1.250 |
| [CJ](reserved/CJ/README.md) | 2 | 3 | tBD | 8.000 | 36.167 | 23.083 | 1.458 |
| [CO](reserved/CO/README.md) | 2 | 4 | tBD | 13.208 | 44.375 | 29.417 | 2.625 |
| [CR](reserved/CR/README.md) | 2 | 5 | tV | 14.166 | 77.416 | 57.834 | 2.291 |
| [D](reserved/D/README.md) | 4 | 2 | tBD | 6.125 | 22.000 | 15.959 | 1.417 |
| [G](reserved/G/README.md) | 4 | 3 | tV | 13.166 | 62.458 | 41.291 | 3.167 |
| [R](reserved/R/README.md) | 4 | 4 | tV | 23.834 | 62.875 | 45.250 | 8.375 |
| [V](reserved/V/README.md) | 4 | 5 | tV | 17.834 | 65.375 | 56.667 | 10.750 |
| [AA](reserved/AA/README.md) | 4 | 2 | tBD | 9.500 | 51.500 | 31.750 | 2.208 |
| [AE](reserved/AE/README.md) | 4 | 3 | tV | 17.834 | 58.333 | 40.250 | 6.083 |
| [AM](reserved/AM/README.md) | 4 | 4 | tV | 28.666 | 56.334 | 35.542 | 16.459 |
| [AN](reserved/AN/README.md) | 4 | 5 | tV | 40.500 | 82.333 | 59.417 | 31.208 |
| [AS](reserved/AS/README.md) | 4 | 2 | tBD | 9.792 | 34.667 | 24.584 | 2.208 |
| [AY](reserved/AY/README.md) | 4 | 3 | tV | 24.584 | 62.583 | 40.334 | 12.000 |
| [BD](reserved/BD/README.md) | 4 | 4 | tV | 26.458 | 65.375 | 48.291 | 11.875 |
| [BH](reserved/BH/README.md) | 4 | 5 | tV | 23.083 | 81.458 | 61.917 | 6.959 |
| [BJ](reserved/BJ/README.md) | 4 | 2 | tBD | 6.709 | 21.625 | 15.709 | 1.375 |
| [BO](reserved/BO/README.md) | 4 | 3 | tV | 22.042 | 53.375 | 39.417 | 7.208 |
| [BP](reserved/BP/README.md) | 4 | 4 | tV | 30.958 | 76.333 | 52.667 | 18.875 |
| [BQ](reserved/BQ/README.md) | 4 | 5 | tV | 33.917 | 102.000 | 76.833 | 14.292 |
| [BT](reserved/BT/README.md) | 4 | 2 | tBD | 10.125 | 35.625 | 21.375 | 2.708 |
| [BU](reserved/BU/README.md) | 4 | 3 | tV | 17.125 | 43.750 | 29.250 | 5.125 |
| [BW](reserved/BW/README.md) | 4 | 4 | tV | 23.959 | 57.042 | 37.459 | 9.500 |
| [BY](reserved/BY/README.md) | 4 | 5 | tV | 65.084 | 72.083 | 49.916 | 36.542 |
| [CI](reserved/CI/README.md) | 4 | 2 | tBD | 9.666 | 32.542 | 19.292 | 2.500 |
| [CJ](reserved/CJ/README.md) | 4 | 3 | tV | 12.250 | 43.625 | 26.792 | 3.583 |
| [CO](reserved/CO/README.md) | 4 | 4 | tV | 19.791 | 53.583 | 31.625 | 14.375 |
| [CR](reserved/CR/README.md) | 4 | 5 | tV | 20.000 | 79.500 | 62.875 | 5.375 |
| [D](reserved/D/README.md) | 64 | 2 | tV | 120.291 | 65.167 | 34.625 | — |
| [G](reserved/G/README.md) | 64 | 3 | sBW | 104.334 | 138.458 | 92.791 | — |
| [R](reserved/R/README.md) | 64 | 4 | sBW | 104.708 | 137.833 | 99.708 | — |
| [V](reserved/V/README.md) | 64 | 5 | sBW | 141.791 | 135.959 | 133.917 | — |
| [AA](reserved/AA/README.md) | 64 | 2 | tV | 539.291 | 103.334 | 70.917 | — |
| [AE](reserved/AE/README.md) | 64 | 3 | sBW | 72.708 | 129.625 | 92.708 | — |
| [AM](reserved/AM/README.md) | 64 | 4 | sBW | 77.916 | 128.417 | 88.583 | — |
| [AN](reserved/AN/README.md) | 64 | 5 | sBW | 129.958 | 180.709 | 131.625 | — |
| [AS](reserved/AS/README.md) | 64 | 2 | tV | 631.875 | 72.834 | 50.291 | — |
| [AY](reserved/AY/README.md) | 64 | 3 | sBW | 114.541 | 152.583 | 108.917 | — |
| [BD](reserved/BD/README.md) | 64 | 4 | sBW | 102.709 | 132.000 | 100.417 | — |
| [BH](reserved/BH/README.md) | 64 | 5 | sBW | 154.708 | 179.666 | 148.542 | — |
| [BJ](reserved/BJ/README.md) | 64 | 2 | tV | 278.125 | 38.208 | 24.666 | — |
| [BO](reserved/BO/README.md) | 64 | 3 | sBW | 85.792 | 120.208 | 90.416 | — |
| [BP](reserved/BP/README.md) | 64 | 4 | sBW | 112.125 | 162.458 | 124.792 | — |
| [BQ](reserved/BQ/README.md) | 64 | 5 | sBW | 172.916 | 213.500 | 181.250 | — |
| [BT](reserved/BT/README.md) | 64 | 2 | tV | 167.875 | 88.792 | 57.791 | — |
| [BU](reserved/BU/README.md) | 64 | 3 | sBW | 53.500 | 86.834 | 54.500 | — |
| [BW](reserved/BW/README.md) | 64 | 4 | sBW | 85.625 | 138.958 | 84.917 | — |
| [BY](reserved/BY/README.md) | 64 | 5 | sBW | 107.333 | 152.667 | 109.250 | — |
| [CI](reserved/CI/README.md) | 64 | 2 | tV | 642.541 | 69.250 | 45.542 | — |
| [CJ](reserved/CJ/README.md) | 64 | 3 | sBW | 50.000 | 90.791 | 56.208 | — |
| [CO](reserved/CO/README.md) | 64 | 4 | sBW | 88.125 | 127.209 | 71.875 | — |
| [CR](reserved/CR/README.md) | 64 | 5 | sBW | 119.584 | 140.750 | 131.042 | — |
| [D](reserved/D/README.md) | 1024 | 2 | sBU | 344.708 | 769.750 | 341.250 | — |
| [G](reserved/G/README.md) | 1024 | 3 | sBU | 928.250 | 1411.250 | 944.292 | — |
| [R](reserved/R/README.md) | 1024 | 4 | sBU | 1285.791 | 1837.459 | 1265.084 | — |
| [V](reserved/V/README.md) | 1024 | 5 | sBU | 1381.500 | 1333.792 | 1418.834 | — |
| [AA](reserved/AA/README.md) | 1024 | 2 | sBU | 584.625 | 854.042 | 582.250 | — |
| [AE](reserved/AE/README.md) | 1024 | 3 | sBU | 762.667 | 1043.500 | 761.208 | — |
| [AM](reserved/AM/README.md) | 1024 | 4 | sBU | 834.542 | 1204.417 | 825.375 | — |
| [AN](reserved/AN/README.md) | 1024 | 5 | sBU | 1264.959 | 1627.125 | 1266.458 | — |
| [AS](reserved/AS/README.md) | 1024 | 2 | sBU | 351.166 | 533.958 | 353.042 | — |
| [AY](reserved/AY/README.md) | 1024 | 3 | sBU | 1095.416 | 1407.958 | 1090.875 | — |
| [BD](reserved/BD/README.md) | 1024 | 4 | sBU | 997.333 | 1424.375 | 994.292 | — |
| [BH](reserved/BH/README.md) | 1024 | 5 | sBU | 1522.875 | 1788.708 | 1512.041 | — |
| [BJ](reserved/BJ/README.md) | 1024 | 2 | sBU | 177.459 | 374.583 | 176.166 | — |
| [BO](reserved/BO/README.md) | 1024 | 3 | sBU | 794.625 | 980.042 | 772.583 | — |
| [BP](reserved/BP/README.md) | 1024 | 4 | sBU | 1142.500 | 1554.833 | 1157.292 | — |
| [BQ](reserved/BQ/README.md) | 1024 | 5 | sBU | 1761.875 | 1914.375 | 1751.709 | — |
| [BT](reserved/BT/README.md) | 1024 | 2 | sBU | 554.708 | 849.500 | 557.708 | — |
| [BU](reserved/BU/README.md) | 1024 | 3 | sBU | 446.541 | 765.209 | 454.167 | — |
| [BW](reserved/BW/README.md) | 1024 | 4 | sBU | 820.042 | 1408.250 | 822.375 | — |
| [BY](reserved/BY/README.md) | 1024 | 5 | sBU | 1091.000 | 1487.834 | 1073.916 | — |
| [CI](reserved/CI/README.md) | 1024 | 2 | sBU | 380.583 | 548.958 | 379.708 | — |
| [CJ](reserved/CJ/README.md) | 1024 | 3 | sBU | 515.959 | 837.750 | 519.458 | — |
| [CO](reserved/CO/README.md) | 1024 | 4 | sBU | 670.125 | 1514.833 | 656.000 | — |
| [CR](reserved/CR/README.md) | 1024 | 5 | sBU | 1352.417 | 1209.625 | 1353.500 | — |

## Pass 2 in microseconds

| Job | Rows | Tables | Method | A or P | B or R | F | D |
| --- | ---: | ---: | --- | ---: | ---: | ---: | ---: |
| [D](reserved/D/README.md) | reader | 2 | pBW | 2.458 | 24.459 | — | — |
| [G](reserved/G/README.md) | reader | 3 | pBW | 4.750 | 51.000 | — | — |
| [R](reserved/R/README.md) | reader | 4 | pBW | 5.833 | 58.417 | — | — |
| [V](reserved/V/README.md) | reader | 5 | pBW | 5.583 | 59.750 | — | — |
| [AA](reserved/AA/README.md) | reader | 2 | pBW | 3.875 | 39.875 | — | — |
| [AE](reserved/AE/README.md) | reader | 3 | pBW | 4.542 | 48.667 | — | — |
| [AM](reserved/AM/README.md) | reader | 4 | pBW | 4.875 | 52.792 | — | — |
| [AN](reserved/AN/README.md) | reader | 5 | pBW | 7.000 | 80.375 | — | — |
| [AS](reserved/AS/README.md) | reader | 2 | pBW | 3.583 | 33.250 | — | — |
| [AY](reserved/AY/README.md) | reader | 3 | pBW | 7.083 | 59.167 | — | — |
| [BD](reserved/BD/README.md) | reader | 4 | pBW | 5.792 | 60.667 | — | — |
| [BH](reserved/BH/README.md) | reader | 5 | pBW | 6.958 | 69.792 | — | — |
| [BJ](reserved/BJ/README.md) | reader | 2 | pBW | 2.167 | 20.750 | — | — |
| [BO](reserved/BO/README.md) | reader | 3 | pBW | 4.459 | 44.292 | — | — |
| [BP](reserved/BP/README.md) | reader | 4 | pBW | 4.959 | 54.125 | — | — |
| [BQ](reserved/BQ/README.md) | reader | 5 | pBW | 7.208 | 76.834 | — | — |
| [BT](reserved/BT/README.md) | reader | 2 | pBW | 3.583 | 34.375 | — | — |
| [BU](reserved/BU/README.md) | reader | 3 | pBW | 4.125 | 42.334 | — | — |
| [BW](reserved/BW/README.md) | reader | 4 | pBW | 4.500 | 47.250 | — | — |
| [BY](reserved/BY/README.md) | reader | 5 | pBW | 7.334 | 73.667 | — | — |
| [CI](reserved/CI/README.md) | reader | 2 | pBW | 3.250 | 31.958 | — | — |
| [CJ](reserved/CJ/README.md) | reader | 3 | pBW | 3.917 | 39.333 | — | — |
| [CO](reserved/CO/README.md) | reader | 4 | pBW | 4.375 | 46.958 | — | — |
| [CR](reserved/CR/README.md) | reader | 5 | pBW | 5.959 | 63.375 | — | — |
| [D](reserved/D/README.md) | 1 | 2 | tAE | 1.375 | 8.084 | 9.167 | 0.417 |
| [G](reserved/G/README.md) | 1 | 3 | tAE | 2.792 | 16.000 | 27.041 | 0.750 |
| [R](reserved/R/README.md) | 1 | 4 | tAE | 3.083 | 22.083 | 30.709 | 0.875 |
| [V](reserved/V/README.md) | 1 | 5 | tAE | 2.875 | 23.000 | 41.375 | 0.875 |
| [AA](reserved/AA/README.md) | 1 | 2 | tAE | 1.000 | 7.792 | 11.083 | 0.375 |
| [AE](reserved/AE/README.md) | 1 | 3 | tAE | 1.125 | 8.334 | 12.458 | 0.416 |
| [AM](reserved/AM/README.md) | 1 | 4 | tAE | 2.750 | 20.083 | 25.666 | 0.792 |
| [AN](reserved/AN/README.md) | 1 | 5 | tAE | 3.333 | 25.583 | 36.584 | 0.917 |
| [AS](reserved/AS/README.md) | 1 | 2 | tAE | 0.917 | 7.417 | 8.875 | 0.333 |
| [AY](reserved/AY/README.md) | 1 | 3 | tAE | 3.000 | 19.083 | 30.417 | 0.750 |
| [BD](reserved/BD/README.md) | 1 | 4 | tAE | 2.916 | 21.042 | 29.250 | 0.791 |
| [BH](reserved/BH/README.md) | 1 | 5 | tAE | 3.666 | 25.667 | 43.167 | 1.083 |
| [BJ](reserved/BJ/README.md) | 1 | 2 | tAE | 1.333 | 8.333 | 8.209 | 0.416 |
| [BO](reserved/BO/README.md) | 1 | 3 | tAE | 2.833 | 18.416 | 26.750 | 0.791 |
| [BP](reserved/BP/README.md) | 1 | 4 | tAE | 3.125 | 21.750 | 31.750 | 0.916 |
| [BQ](reserved/BQ/README.md) | 1 | 5 | tAE | 3.792 | 26.583 | 51.209 | 1.000 |
| [BT](reserved/BT/README.md) | 1 | 2 | tAE | 2.167 | 11.916 | 16.209 | 0.542 |
| [BU](reserved/BU/README.md) | 1 | 3 | tAE | 2.500 | 15.625 | 22.709 | 0.750 |
| [BW](reserved/BW/README.md) | 1 | 4 | tAE | 2.750 | 18.709 | 30.500 | 0.750 |
| [BY](reserved/BY/README.md) | 1 | 5 | tAE | 3.208 | 22.625 | 34.167 | 0.875 |
| [CI](reserved/CI/README.md) | 1 | 2 | tAE | 2.083 | 10.792 | 14.833 | 0.541 |
| [CJ](reserved/CJ/README.md) | 1 | 3 | tAE | 2.333 | 14.875 | 17.542 | 0.625 |
| [CO](reserved/CO/README.md) | 1 | 4 | tAE | 2.541 | 21.458 | 23.166 | 0.791 |
| [CR](reserved/CR/README.md) | 1 | 5 | tAE | 3.208 | 25.584 | 45.375 | 1.000 |
| [D](reserved/D/README.md) | 2 | 2 | tBD | 4.584 | 20.292 | 12.250 | 0.750 |
| [G](reserved/G/README.md) | 2 | 3 | tBD | 8.667 | 46.917 | 30.334 | 1.417 |
| [R](reserved/R/README.md) | 2 | 4 | tBD | 9.292 | 54.417 | 38.750 | 1.333 |
| [V](reserved/V/README.md) | 2 | 5 | tV | 12.792 | 61.792 | 50.500 | 2.125 |
| [AA](reserved/AA/README.md) | 2 | 2 | tBD | 6.916 | 45.917 | 29.916 | 0.916 |
| [AE](reserved/AE/README.md) | 2 | 3 | tBD | 8.791 | 52.208 | 33.584 | 1.334 |
| [AM](reserved/AM/README.md) | 2 | 4 | tBD | 12.917 | 48.458 | 30.584 | 2.708 |
| [AN](reserved/AN/README.md) | 2 | 5 | tV | 15.500 | 58.750 | 39.916 | 3.292 |
| [AS](reserved/AS/README.md) | 2 | 2 | tBD | 7.041 | 32.584 | 22.459 | 1.041 |
| [AY](reserved/AY/README.md) | 2 | 3 | tBD | 11.750 | 51.916 | 36.167 | 2.125 |
| [BD](reserved/BD/README.md) | 2 | 4 | tBD | 13.584 | 52.875 | 36.958 | 2.250 |
| [BH](reserved/BH/README.md) | 2 | 5 | tV | 13.625 | 73.750 | 54.958 | 1.625 |
| [BJ](reserved/BJ/README.md) | 2 | 2 | tBD | 4.417 | 18.875 | 13.958 | 0.625 |
| [BO](reserved/BO/README.md) | 2 | 3 | tBD | 9.708 | 46.166 | 33.083 | 1.625 |
| [BP](reserved/BP/README.md) | 2 | 4 | tBD | 12.042 | 50.875 | 41.042 | 2.042 |
| [BQ](reserved/BQ/README.md) | 2 | 5 | tV | 15.167 | 83.875 | 65.583 | 2.208 |
| [BT](reserved/BT/README.md) | 2 | 2 | tBD | 7.000 | 33.959 | 19.625 | 0.958 |
| [BU](reserved/BU/README.md) | 2 | 3 | tBD | 8.667 | 41.166 | 27.084 | 1.334 |
| [BW](reserved/BW/README.md) | 2 | 4 | tBD | 10.459 | 57.167 | 43.125 | 1.791 |
| [BY](reserved/BY/README.md) | 2 | 5 | tV | 18.167 | 57.833 | 41.208 | 2.958 |
| [CI](reserved/CI/README.md) | 2 | 2 | tBD | 6.416 | 29.625 | 17.166 | 0.875 |
| [CJ](reserved/CJ/README.md) | 2 | 3 | tBD | 7.667 | 35.042 | 22.291 | 1.166 |
| [CO](reserved/CO/README.md) | 2 | 4 | tBD | 11.625 | 44.208 | 29.416 | 1.834 |
| [CR](reserved/CR/README.md) | 2 | 5 | tV | 13.792 | 74.541 | 56.125 | 1.792 |
| [D](reserved/D/README.md) | 4 | 2 | tBD | 5.833 | 20.958 | 13.625 | 1.042 |
| [G](reserved/G/README.md) | 4 | 3 | tV | 11.708 | 58.125 | 36.667 | 2.208 |
| [R](reserved/R/README.md) | 4 | 4 | tV | 22.167 | 61.000 | 43.166 | 5.833 |
| [V](reserved/V/README.md) | 4 | 5 | tV | 17.541 | 63.042 | 56.208 | 7.750 |
| [AA](reserved/AA/README.md) | 4 | 2 | tBD | 8.708 | 50.000 | 30.833 | 1.750 |
| [AE](reserved/AE/README.md) | 4 | 3 | tV | 16.542 | 55.833 | 39.041 | 4.500 |
| [AM](reserved/AM/README.md) | 4 | 4 | tV | 27.750 | 55.625 | 35.250 | 12.125 |
| [AN](reserved/AN/README.md) | 4 | 5 | tV | 36.792 | 79.209 | 53.167 | 21.167 |
| [AS](reserved/AS/README.md) | 4 | 2 | tBD | 9.500 | 33.333 | 23.166 | 2.041 |
| [AY](reserved/AY/README.md) | 4 | 3 | tV | 23.625 | 61.667 | 39.458 | 7.750 |
| [BD](reserved/BD/README.md) | 4 | 4 | tV | 24.667 | 58.334 | 44.125 | 8.125 |
| [BH](reserved/BH/README.md) | 4 | 5 | tV | 22.042 | 78.584 | 58.458 | 4.958 |
| [BJ](reserved/BJ/README.md) | 4 | 2 | tBD | 5.667 | 19.916 | 14.291 | 1.208 |
| [BO](reserved/BO/README.md) | 4 | 3 | tV | 19.750 | 46.625 | 33.667 | 4.959 |
| [BP](reserved/BP/README.md) | 4 | 4 | tV | 29.041 | 68.333 | 45.792 | 13.583 |
| [BQ](reserved/BQ/README.md) | 4 | 5 | tV | 34.000 | 104.834 | 77.416 | 11.083 |
| [BT](reserved/BT/README.md) | 4 | 2 | tBD | 9.375 | 34.208 | 20.167 | 2.166 |
| [BU](reserved/BU/README.md) | 4 | 3 | tV | 17.083 | 44.292 | 29.167 | 3.875 |
| [BW](reserved/BW/README.md) | 4 | 4 | tV | 24.125 | 55.792 | 37.291 | 7.333 |
| [BY](reserved/BY/README.md) | 4 | 5 | tV | 61.583 | 72.042 | 46.417 | 28.542 |
| [CI](reserved/CI/README.md) | 4 | 2 | tBD | 8.833 | 31.625 | 18.625 | 2.000 |
| [CJ](reserved/CJ/README.md) | 4 | 3 | tV | 11.875 | 42.292 | 25.250 | 2.709 |
| [CO](reserved/CO/README.md) | 4 | 4 | tV | 19.750 | 55.959 | 32.625 | 9.459 |
| [CR](reserved/CR/README.md) | 4 | 5 | tV | 19.208 | 76.791 | 61.083 | 3.875 |
| [D](reserved/D/README.md) | 64 | 2 | tV | 106.291 | 60.500 | 33.959 | — |
| [G](reserved/G/README.md) | 64 | 3 | sBW | 114.625 | 128.667 | 89.917 | — |
| [R](reserved/R/README.md) | 64 | 4 | sBW | 101.916 | 133.125 | 98.792 | — |
| [V](reserved/V/README.md) | 64 | 5 | sBW | 132.916 | 123.875 | 138.666 | — |
| [AA](reserved/AA/README.md) | 64 | 2 | tV | 536.584 | 100.584 | 67.459 | — |
| [AE](reserved/AE/README.md) | 64 | 3 | sBW | 70.291 | 123.041 | 90.125 | — |
| [AM](reserved/AM/README.md) | 64 | 4 | sBW | 74.667 | 122.791 | 88.375 | — |
| [AN](reserved/AN/README.md) | 64 | 5 | sBW | 127.500 | 178.042 | 130.167 | — |
| [AS](reserved/AS/README.md) | 64 | 2 | tV | 649.458 | 73.792 | 46.417 | — |
| [AY](reserved/AY/README.md) | 64 | 3 | sBW | 109.833 | 147.500 | 101.042 | — |
| [BD](reserved/BD/README.md) | 64 | 4 | sBW | 117.042 | 165.792 | 137.375 | — |
| [BH](reserved/BH/README.md) | 64 | 5 | sBW | 160.083 | 171.666 | 141.209 | — |
| [BJ](reserved/BJ/README.md) | 64 | 2 | tV | 284.208 | 37.250 | 24.750 | — |
| [BO](reserved/BO/README.md) | 64 | 3 | sBW | 77.042 | 111.292 | 85.792 | — |
| [BP](reserved/BP/README.md) | 64 | 4 | sBW | 103.500 | 152.167 | 116.583 | — |
| [BQ](reserved/BQ/README.md) | 64 | 5 | sBW | 164.834 | 207.417 | 175.291 | — |
| [BT](reserved/BT/README.md) | 64 | 2 | tV | 167.959 | 83.083 | 54.459 | — |
| [BU](reserved/BU/README.md) | 64 | 3 | sBW | 52.291 | 83.209 | 54.084 | — |
| [BW](reserved/BW/README.md) | 64 | 4 | sBW | 85.541 | 138.958 | 83.916 | — |
| [BY](reserved/BY/README.md) | 64 | 5 | sBW | 99.833 | 148.583 | 104.500 | — |
| [CI](reserved/CI/README.md) | 64 | 2 | tV | 610.250 | 65.500 | 44.667 | — |
| [CJ](reserved/CJ/README.md) | 64 | 3 | sBW | 47.833 | 85.375 | 53.416 | — |
| [CO](reserved/CO/README.md) | 64 | 4 | sBW | 86.459 | 121.542 | 73.375 | — |
| [CR](reserved/CR/README.md) | 64 | 5 | sBW | 120.708 | 140.417 | 131.500 | — |
| [D](reserved/D/README.md) | 1024 | 2 | sBU | 381.208 | 774.000 | 379.625 | — |
| [G](reserved/G/README.md) | 1024 | 3 | sBU | 769.584 | 1268.000 | 774.667 | — |
| [R](reserved/R/README.md) | 1024 | 4 | sBU | 976.041 | 1337.417 | 972.750 | — |
| [V](reserved/V/README.md) | 1024 | 5 | sBU | 1140.833 | 1028.416 | 1150.375 | — |
| [AA](reserved/AA/README.md) | 1024 | 2 | sBU | 566.416 | 823.041 | 563.875 | — |
| [AE](reserved/AE/README.md) | 1024 | 3 | sBU | 778.833 | 1075.667 | 796.667 | — |
| [AM](reserved/AM/README.md) | 1024 | 4 | sBU | 814.916 | 1097.458 | 815.125 | — |
| [AN](reserved/AN/README.md) | 1024 | 5 | sBU | 1238.875 | 1564.375 | 1225.417 | — |
| [AS](reserved/AS/README.md) | 1024 | 2 | sBU | 354.083 | 514.208 | 349.667 | — |
| [AY](reserved/AY/README.md) | 1024 | 3 | sBU | 1066.042 | 1375.583 | 1068.833 | — |
| [BD](reserved/BD/README.md) | 1024 | 4 | sBU | 903.875 | 1220.208 | 907.917 | — |
| [BH](reserved/BH/README.md) | 1024 | 5 | sBU | 1292.208 | 1535.417 | 1298.208 | — |
| [BJ](reserved/BJ/README.md) | 1024 | 2 | sBU | 168.875 | 351.500 | 168.500 | — |
| [BO](reserved/BO/README.md) | 1024 | 3 | sBU | 733.916 | 926.292 | 731.833 | — |
| [BP](reserved/BP/README.md) | 1024 | 4 | sBU | 1013.000 | 1321.875 | 1012.500 | — |
| [BQ](reserved/BQ/README.md) | 1024 | 5 | sBU | 1690.917 | 1900.000 | 1681.334 | — |
| [BT](reserved/BT/README.md) | 1024 | 2 | sBU | 512.541 | 751.042 | 508.458 | — |
| [BU](reserved/BU/README.md) | 1024 | 3 | sBU | 418.042 | 685.750 | 411.166 | — |
| [BW](reserved/BW/README.md) | 1024 | 4 | sBU | 772.375 | 1327.208 | 764.292 | — |
| [BY](reserved/BY/README.md) | 1024 | 5 | sBU | 962.375 | 1335.667 | 961.917 | — |
| [CI](reserved/CI/README.md) | 1024 | 2 | sBU | 391.500 | 516.833 | 389.209 | — |
| [CJ](reserved/CJ/README.md) | 1024 | 3 | sBU | 502.792 | 814.958 | 504.417 | — |
| [CO](reserved/CO/README.md) | 1024 | 4 | sBU | 615.041 | 1236.458 | 619.875 | — |
| [CR](reserved/CR/README.md) | 1024 | 5 | sBU | 1263.875 | 1204.083 | 1257.042 | — |
