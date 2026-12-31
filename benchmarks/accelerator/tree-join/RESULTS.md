# Does skipping the matches help on the very first command?

[Frozen study plan](PLAN.md) · [Pass one](measurements/join-1.jsonl) · [Pass two](measurements/join-2.jsonl) · [Verification](audit.py)

On the 72 reserved jobs the indexed enumerator took **1.156×** and **1.032×** the total time of the compiled reduction. The reduction won 54 and 40 of the 72 comparisons. The study missed the full twofold target. The target also requires a twofold gain in each size and no job more than 10% slower in either pass. A loss on one size or a single slow case can rule it out.

Each pass covers 151 files with five methods and five launches per method. In all 7,550 child processes the full output matched the reference bytes. The second pass reversed both file and method order. It used a different Python runtime too, so this is a sensitivity check and cannot isolate order effects. The numbers refer to one Apple Silicon Mac. Workload preparation, compilation and converting existing records to JT01 are outside the clock. The timer includes child launch, loading, planning, writing the full answer and exit. System caches may be warm. No training or persistent application cache is used.

## The five commands

* C runs the [compiled reduction](native/CR/candidate.rs).
* E runs the [indexed enumerator](native/enumerate.rs) in the same executable. It drops impossible branches and visits every remaining complete match.
* P runs the [exact Python reduction](python/BD/candidate.py).
* S runs the [rewritten SQLite query](sql/BO/candidate.py).
* Q runs the [direct SQL join](sql/BJ/candidate.py).

Both SQL commands include Python startup, new database creation and inserts. They measure a new job from the same file. The comparison cannot estimate latency on a database that is already loaded or indexed.

## Whole-command results

Divide each baseline’s sum of file medians by the sum for C. A value above one favors C. Wins, ties, losses and extremes compare C with E. The seven controlled examples are never pooled with the application results.

| Pass | Set | Size | Files | E/C | W / T / L | Min E/C | Max E/C | P/C | S/C | Q/C |
| ---: | --- | ---: | ---: | ---: | --- | ---: | ---: | ---: | ---: | ---: |
| 1 | Reserved | All | 72 | 1.156× | 54 / 0 / 18 | 0.777× | 2.408× | 4.618× | 7.885× | 7.866× |
| 1 | Reserved | 16 | 24 | 1.038× | 15 / 0 / 9 | 0.777× | 1.518× | 4.861× | 5.523× | 5.458× |
| 1 | Reserved | 1024 | 24 | 1.065× | 18 / 0 / 6 | 0.914× | 1.335× | 4.994× | 5.978× | 6.574× |
| 1 | Reserved | 8192 | 24 | 1.300× | 21 / 0 / 3 | 0.862× | 2.408× | 4.195× | 10.815× | 10.410× |
| 1 | Familiar | All | 72 | 1.116× | 49 / 0 / 23 | 0.567× | 1.706× | 4.324× | 8.024× | 8.662× |
| 1 | Familiar | 16 | 24 | 0.988× | 15 / 0 / 9 | 0.567× | 1.272× | 4.841× | 5.512× | 5.414× |
| 1 | Familiar | 1024 | 24 | 1.012× | 15 / 0 / 9 | 0.678× | 1.343× | 4.606× | 5.557× | 6.340× |
| 1 | Familiar | 8192 | 24 | 1.263× | 19 / 0 / 5 | 0.709× | 1.706× | 3.820× | 11.204× | 12.197× |
| 1 | Controlled | All | 7 | 1.520× | 3 / 0 / 4 | 0.767× | 3.538× | 4.159× | 4.861× | 103.281× |
| 2 | Reserved | All | 72 | 1.032× | 40 / 0 / 32 | 0.688× | 1.589× | 3.895× | 6.494× | 6.647× |
| 2 | Reserved | 16 | 24 | 0.956× | 11 / 0 / 13 | 0.702× | 1.218× | 4.238× | 4.743× | 4.732× |
| 2 | Reserved | 1024 | 24 | 1.019× | 12 / 0 / 12 | 0.696× | 1.589× | 4.062× | 4.756× | 5.330× |
| 2 | Reserved | 8192 | 24 | 1.091× | 17 / 0 / 7 | 0.688× | 1.492× | 3.546× | 8.911× | 8.873× |
| 2 | Familiar | All | 72 | 1.122× | 46 / 0 / 26 | 0.665× | 1.891× | 3.947× | 7.102× | 7.723× |
| 2 | Familiar | 16 | 24 | 1.061× | 17 / 0 / 7 | 0.850× | 1.414× | 4.356× | 4.877× | 4.834× |
| 2 | Familiar | 1024 | 24 | 0.997× | 10 / 0 / 14 | 0.665× | 1.364× | 3.971× | 4.582× | 5.288× |
| 2 | Familiar | 8192 | 24 | 1.255× | 19 / 0 / 5 | 0.924× | 1.891× | 3.669× | 10.388× | 11.367× |
| 2 | Controlled | All | 7 | 1.738× | 5 / 0 / 2 | 0.768× | 3.118× | 4.090× | 4.645× | 103.557× |

## What happens when there are many matches?

The same four child tables each contribute d matching choices per root. The input contains 1 + 4d rows. The result represents d⁴ complete selections. C, P and S can multiply four counts and four sums. E and Q account for every selection individually. A one-row output does not imply equal work. This synthetic case isolates a mechanism and says nothing about how often it occurs.

| Pass | d | Rows | Matches | C ms | E ms | P ms | S ms | Q ms | E/C | Q/S |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | 1 | 5 | 1 | 7.768 | 7.073 | 33.313 | 40.503 | 39.171 | 0.910× | 0.967× |
| 1 | 4 | 17 | 256 | 7.684 | 7.457 | 40.848 | 41.951 | 41.344 | 0.971× | 0.986× |
| 1 | 8 | 33 | 4,096 | 5.657 | 6.566 | 36.217 | 41.215 | 40.990 | 1.161× | 0.995× |
| 1 | 16 | 65 | 65,536 | 7.831 | 7.780 | 37.147 | 42.768 | 58.227 | 0.993× | 1.361× |
| 1 | 32 | 129 | 1,048,576 | 13.349 | 10.238 | 34.752 | 42.089 | 311.790 | 0.767× | 7.408× |
| 1 | 48 | 193 | 5,308,416 | 11.397 | 20.584 | 44.703 | 47.686 | 1382.323 | 1.806× | 28.988× |
| 1 | 64 | 257 | 16,777,216 | 10.858 | 38.409 | 41.471 | 57.540 | 4792.296 | 3.538× | 83.286× |
| 2 | 1 | 5 | 1 | 9.290 | 8.331 | 34.255 | 42.867 | 40.031 | 0.897× | 0.934× |
| 2 | 4 | 17 | 256 | 8.454 | 8.904 | 34.602 | 38.053 | 38.724 | 1.053× | 1.018× |
| 2 | 8 | 33 | 4,096 | 9.352 | 7.181 | 37.322 | 39.130 | 39.235 | 0.768× | 1.003× |
| 2 | 16 | 65 | 65,536 | 9.338 | 9.548 | 34.985 | 36.913 | 53.649 | 1.023× | 1.453× |
| 2 | 32 | 129 | 1,048,576 | 8.196 | 19.965 | 37.163 | 43.250 | 316.733 | 2.436× | 7.323× |
| 2 | 48 | 193 | 5,308,416 | 6.106 | 17.716 | 36.184 | 50.743 | 1365.990 | 2.901× | 26.920× |
| 2 | 64 | 257 | 16,777,216 | 11.965 | 37.301 | 41.959 | 40.257 | 4638.673 | 3.118× | 115.226× |

## Build fingerprints

Compiled program SHA-256 `533eb81afa6e10bf60e1033d4ed5f1fb9797ab70ff92560b70e626f7d41c6424`

Process timer SHA-256 `9d88d2a12b9b9f730fba540425fd30df1fd0fcc09b1233a617e8949714ee151b`

* Pass 1 used CPython 3.13.18 and SQLite 3.54.1.
* Pass 2 used CPython 3.15.3 and SQLite 3.55.0.

## Application medians

Times are in milliseconds. The generator size need not equal its row count. The listed count of matches includes duplicates. Each link describes the job.

### Pass 1

| Set | Job | Size | Rows | Matches | Groups | C | E | P | S | Q | E/C | Q/S |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Reserved | [D](new/D/README.md) | 16 | 39 | 308 | 1 | 6.770 | 7.034 | 33.590 | 38.305 | 38.426 | 1.039× | 1.003× |
| Reserved | [G](new/G/README.md) | 16 | 52 | 384 | 1 | 7.173 | 9.471 | 33.498 | 40.481 | 37.525 | 1.320× | 0.927× |
| Reserved | [R](new/R/README.md) | 16 | 28 | 96 | 3 | 7.846 | 8.549 | 33.162 | 41.647 | 39.715 | 1.090× | 0.954× |
| Reserved | [V](new/V/README.md) | 16 | 37 | 61 | 9 | 6.803 | 8.367 | 39.301 | 41.906 | 41.425 | 1.230× | 0.989× |
| Reserved | [AA](new/AA/README.md) | 16 | 28 | 160 | 1 | 7.234 | 7.439 | 33.726 | 39.324 | 38.171 | 1.028× | 0.971× |
| Reserved | [AE](new/AE/README.md) | 16 | 41 | 384 | 9 | 6.898 | 8.221 | 34.824 | 41.764 | 39.262 | 1.192× | 0.940× |
| Reserved | [AM](new/AM/README.md) | 16 | 55 | 22 | 1 | 7.799 | 7.577 | 36.270 | 39.868 | 39.731 | 0.972× | 0.997× |
| Reserved | [AN](new/AN/README.md) | 16 | 35 | 42 | 2 | 6.116 | 6.281 | 34.200 | 34.612 | 36.349 | 1.027× | 1.050× |
| Reserved | [AS](new/AS/README.md) | 16 | 41 | 164 | 4 | 6.732 | 7.759 | 37.387 | 40.423 | 41.453 | 1.153× | 1.025× |
| Reserved | [AY](new/AY/README.md) | 16 | 27 | 144 | 1 | 7.045 | 8.434 | 35.597 | 39.172 | 39.163 | 1.197× | 1.000× |
| Reserved | [BD](new/BD/README.md) | 16 | 43 | 148 | 1 | 7.798 | 8.190 | 36.399 | 41.910 | 41.585 | 1.050× | 0.992× |
| Reserved | [BH](new/BH/README.md) | 16 | 25 | 64 | 1 | 7.623 | 6.718 | 33.131 | 41.486 | 37.621 | 0.881× | 0.907× |
| Reserved | [BJ](new/BJ/README.md) | 16 | 56 | 100 | 4 | 7.122 | 6.321 | 35.873 | 39.069 | 39.549 | 0.888× | 1.012× |
| Reserved | [BO](new/BO/README.md) | 16 | 61 | 508 | 2 | 7.408 | 7.848 | 38.054 | 43.721 | 39.825 | 1.059× | 0.911× |
| Reserved | [BP](new/BP/README.md) | 16 | 66 | 32 | 1 | 6.384 | 6.666 | 35.350 | 40.741 | 41.011 | 1.044× | 1.007× |
| Reserved | [BQ](new/BQ/README.md) | 16 | 48 | 144 | 1 | 6.158 | 7.559 | 35.236 | 45.493 | 40.450 | 1.227× | 0.889× |
| Reserved | [BT](new/BT/README.md) | 16 | 39 | 174 | 1 | 7.454 | 7.554 | 38.569 | 38.878 | 42.575 | 1.013× | 1.095× |
| Reserved | [BU](new/BU/README.md) | 16 | 32 | 152 | 1 | 10.542 | 8.948 | 31.815 | 39.360 | 41.829 | 0.849× | 1.063× |
| Reserved | [BW](new/BW/README.md) | 16 | 42 | 640 | 5 | 7.307 | 7.001 | 36.477 | 38.918 | 40.035 | 0.958× | 1.029× |
| Reserved | [BY](new/BY/README.md) | 16 | 46 | 128 | 1 | 6.421 | 9.748 | 37.611 | 43.739 | 38.514 | 1.518× | 0.881× |
| Reserved | [CI](new/CI/README.md) | 16 | 36 | 32 | 1 | 8.197 | 6.371 | 36.872 | 37.420 | 40.071 | 0.777× | 1.071× |
| Reserved | [CJ](new/CJ/README.md) | 16 | 47 | 432 | 1 | 7.770 | 6.875 | 35.772 | 41.282 | 44.843 | 0.885× | 1.086× |
| Reserved | [CO](new/CO/README.md) | 16 | 60 | 27 | 1 | 7.226 | 6.000 | 34.181 | 37.085 | 37.413 | 0.830× | 1.009× |
| Reserved | [CR](new/CR/README.md) | 16 | 54 | 336 | 1 | 7.029 | 6.547 | 33.116 | 39.172 | 37.843 | 0.931× | 0.966× |
| Reserved | [D](new/D/README.md) | 1024 | 2193 | 36464 | 6 | 7.359 | 8.291 | 35.652 | 41.320 | 49.354 | 1.127× | 1.194× |
| Reserved | [G](new/G/README.md) | 1024 | 2534 | 27152 | 10 | 6.536 | 6.904 | 33.098 | 41.946 | 54.247 | 1.056× | 1.293× |
| Reserved | [R](new/R/README.md) | 1024 | 1868 | 44844 | 185 | 6.485 | 7.123 | 34.018 | 42.336 | 51.210 | 1.098× | 1.210× |
| Reserved | [V](new/V/README.md) | 1024 | 1414 | 3830 | 10 | 7.034 | 8.002 | 36.629 | 41.115 | 40.964 | 1.138× | 0.996× |
| Reserved | [AA](new/AA/README.md) | 1024 | 1169 | 6056 | 22 | 6.091 | 6.548 | 35.782 | 40.747 | 41.218 | 1.075× | 1.012× |
| Reserved | [AE](new/AE/README.md) | 1024 | 1798 | 39857 | 139 | 7.386 | 7.085 | 35.684 | 40.242 | 56.120 | 0.959× | 1.395× |
| Reserved | [AM](new/AM/README.md) | 1024 | 1515 | 7036 | 4 | 7.436 | 6.995 | 34.116 | 40.598 | 41.323 | 0.941× | 1.018× |
| Reserved | [AN](new/AN/README.md) | 1024 | 2119 | 3014 | 9 | 5.984 | 6.816 | 35.634 | 40.600 | 41.257 | 1.139× | 1.016× |
| Reserved | [AS](new/AS/README.md) | 1024 | 2503 | 8439 | 17 | 6.280 | 7.192 | 32.873 | 39.825 | 40.141 | 1.145× | 1.008× |
| Reserved | [AY](new/AY/README.md) | 1024 | 1634 | 16386 | 13 | 7.711 | 8.248 | 36.613 | 42.948 | 43.707 | 1.070× | 1.018× |
| Reserved | [BD](new/BD/README.md) | 1024 | 1705 | 9961 | 11 | 7.751 | 7.520 | 35.887 | 40.810 | 43.279 | 0.970× | 1.061× |
| Reserved | [BH](new/BH/README.md) | 1024 | 1537 | 14605 | 8 | 5.597 | 6.561 | 39.479 | 41.489 | 45.070 | 1.172× | 1.086× |
| Reserved | [BJ](new/BJ/README.md) | 1024 | 1471 | 8795 | 174 | 7.726 | 7.755 | 36.634 | 43.050 | 46.100 | 1.004× | 1.071× |
| Reserved | [BO](new/BO/README.md) | 1024 | 2665 | 67144 | 3 | 7.731 | 10.321 | 42.511 | 49.691 | 59.333 | 1.335× | 1.194× |
| Reserved | [BP](new/BP/README.md) | 1024 | 1370 | 19675 | 3 | 7.069 | 6.871 | 35.120 | 39.695 | 44.924 | 0.972× | 1.132× |
| Reserved | [BQ](new/BQ/README.md) | 1024 | 1432 | 16496 | 10 | 6.159 | 6.852 | 33.331 | 41.610 | 44.047 | 1.112× | 1.059× |
| Reserved | [BT](new/BT/README.md) | 1024 | 1478 | 6429 | 14 | 7.041 | 7.713 | 34.997 | 43.311 | 42.550 | 1.095× | 0.982× |
| Reserved | [BU](new/BU/README.md) | 1024 | 1906 | 28607 | 29 | 6.359 | 7.592 | 33.581 | 39.919 | 46.849 | 1.194× | 1.174× |
| Reserved | [BW](new/BW/README.md) | 1024 | 1663 | 72009 | 7 | 7.988 | 7.538 | 35.403 | 43.859 | 54.987 | 0.944× | 1.254× |
| Reserved | [BY](new/BY/README.md) | 1024 | 2405 | 14632 | 68 | 6.408 | 5.854 | 35.347 | 52.174 | 42.889 | 0.914× | 0.822× |
| Reserved | [CI](new/CI/README.md) | 1024 | 2343 | 3417 | 11 | 6.324 | 6.504 | 32.225 | 39.777 | 39.357 | 1.029× | 0.989× |
| Reserved | [CJ](new/CJ/README.md) | 1024 | 1320 | 72770 | 6 | 10.591 | 11.614 | 34.923 | 46.719 | 58.945 | 1.097× | 1.262× |
| Reserved | [CO](new/CO/README.md) | 1024 | 2015 | 2017 | 5 | 8.318 | 8.374 | 39.230 | 45.033 | 46.258 | 1.007× | 1.027× |
| Reserved | [CR](new/CR/README.md) | 1024 | 2160 | 24207 | 10 | 7.535 | 7.765 | 34.626 | 42.878 | 49.352 | 1.031× | 1.151× |
| Reserved | [D](new/D/README.md) | 8192 | 17634 | 287956 | 96 | 12.012 | 21.026 | 48.397 | 60.823 | 134.530 | 1.750× | 2.212× |
| Reserved | [G](new/G/README.md) | 8192 | 20095 | 185096 | 108 | 18.533 | 15.968 | 52.231 | 96.292 | 141.765 | 0.862× | 1.472× |
| Reserved | [R](new/R/README.md) | 8192 | 14514 | 264318 | 1503 | 9.011 | 16.122 | 43.782 | 57.139 | 171.993 | 1.789× | 3.010× |
| Reserved | [V](new/V/README.md) | 8192 | 11243 | 30768 | 10 | 7.679 | 9.125 | 39.621 | 52.427 | 60.344 | 1.188× | 1.151× |
| Reserved | [AA](new/AA/README.md) | 8192 | 8803 | 80136 | 11 | 10.861 | 11.744 | 44.081 | 52.303 | 78.196 | 1.081× | 1.495× |
| Reserved | [AE](new/AE/README.md) | 8192 | 14128 | 266679 | 1108 | 12.310 | 15.685 | 48.300 | 62.909 | 153.333 | 1.274× | 2.437× |
| Reserved | [AM](new/AM/README.md) | 8192 | 11865 | 60402 | 31 | 8.624 | 11.405 | 38.688 | 61.026 | 68.323 | 1.322× | 1.120× |
| Reserved | [AN](new/AN/README.md) | 8192 | 16623 | 25178 | 9 | 11.235 | 12.819 | 41.814 | 58.049 | 62.267 | 1.141× | 1.073× |
| Reserved | [AS](new/AS/README.md) | 8192 | 20294 | 76919 | 43 | 9.781 | 11.304 | 40.299 | 117.232 | 81.136 | 1.156× | 0.692× |
| Reserved | [AY](new/AY/README.md) | 8192 | 12998 | 153260 | 101 | 13.609 | 12.873 | 47.168 | 64.073 | 104.889 | 0.946× | 1.637× |
| Reserved | [BD](new/BD/README.md) | 8192 | 12063 | 84824 | 86 | 10.470 | 11.601 | 41.706 | 53.588 | 75.635 | 1.108× | 1.411× |
| Reserved | [BH](new/BH/README.md) | 8192 | 10509 | 130297 | 12 | 7.504 | 8.739 | 45.633 | 46.739 | 86.736 | 1.165× | 1.856× |
| Reserved | [BJ](new/BJ/README.md) | 8192 | 11183 | 68505 | 1369 | 8.325 | 12.591 | 38.208 | 62.040 | 78.367 | 1.512× | 1.263× |
| Reserved | [BO](new/BO/README.md) | 8192 | 16521 | 529927 | 3 | 11.921 | 17.391 | 51.886 | 116.054 | 193.561 | 1.459× | 1.668× |
| Reserved | [BP](new/BP/README.md) | 8192 | 10365 | 125803 | 6 | 8.747 | 8.634 | 47.862 | 59.307 | 97.532 | 0.987× | 1.645× |
| Reserved | [BQ](new/BQ/README.md) | 8192 | 11159 | 167460 | 71 | 6.816 | 16.410 | 35.953 | 148.173 | 92.664 | 2.408× | 0.625× |
| Reserved | [BT](new/BT/README.md) | 8192 | 11278 | 70164 | 16 | 10.132 | 12.561 | 46.199 | 168.798 | 87.099 | 1.240× | 0.516× |
| Reserved | [BU](new/BU/README.md) | 8192 | 15170 | 234714 | 228 | 10.916 | 12.928 | 44.959 | 68.529 | 128.759 | 1.184× | 1.879× |
| Reserved | [BW](new/BW/README.md) | 8192 | 11685 | 500377 | 7 | 11.521 | 14.519 | 41.493 | 57.546 | 186.247 | 1.260× | 3.236× |
| Reserved | [BY](new/BY/README.md) | 8192 | 18931 | 89303 | 546 | 9.067 | 21.080 | 49.923 | 868.658 | 111.685 | 2.325× | 0.129× |
| Reserved | [CI](new/CI/README.md) | 8192 | 18748 | 30507 | 86 | 11.364 | 12.846 | 44.597 | 62.650 | 66.671 | 1.130× | 1.064× |
| Reserved | [CJ](new/CJ/README.md) | 8192 | 9033 | 523325 | 18 | 10.066 | 11.171 | 42.724 | 60.023 | 179.137 | 1.110× | 2.984× |
| Reserved | [CO](new/CO/README.md) | 8192 | 15725 | 15766 | 35 | 11.219 | 12.414 | 40.503 | 208.671 | 58.133 | 1.107× | 0.279× |
| Reserved | [CR](new/CR/README.md) | 8192 | 17098 | 176239 | 75 | 10.497 | 16.838 | 42.164 | 64.726 | 126.680 | 1.604× | 1.957× |
| Familiar | [BT](applications/BT/README.md) | 16 | 35 | 33 | 1 | 7.175 | 7.424 | 34.757 | 39.629 | 38.837 | 1.035× | 0.980× |
| Familiar | [BU](applications/BU/README.md) | 16 | 34 | 160 | 2 | 9.488 | 6.832 | 33.782 | 44.672 | 37.303 | 0.720× | 0.835× |
| Familiar | [BW](applications/BW/README.md) | 16 | 32 | 192 | 1 | 11.230 | 6.367 | 33.476 | 41.730 | 41.789 | 0.567× | 1.001× |
| Familiar | [BY](applications/BY/README.md) | 16 | 42 | 252 | 4 | 6.467 | 7.475 | 33.410 | 38.392 | 36.354 | 1.156× | 0.947× |
| Familiar | [CI](applications/CI/README.md) | 16 | 50 | 1004 | 1 | 7.262 | 6.309 | 37.951 | 37.112 | 39.727 | 0.869× | 1.070× |
| Familiar | [CJ](applications/CJ/README.md) | 16 | 46 | 208 | 2 | 6.752 | 7.061 | 33.852 | 37.760 | 38.197 | 1.046× | 1.012× |
| Familiar | [CO](applications/CO/README.md) | 16 | 34 | 21 | 1 | 6.232 | 6.627 | 31.250 | 38.033 | 36.796 | 1.063× | 0.967× |
| Familiar | [CR](applications/CR/README.md) | 16 | 32 | 73 | 2 | 6.667 | 8.437 | 37.271 | 39.718 | 37.718 | 1.266× | 0.950× |
| Familiar | [D](applications/D/README.md) | 16 | 43 | 294 | 1 | 6.924 | 7.260 | 34.852 | 39.299 | 38.978 | 1.048× | 0.992× |
| Familiar | [G](applications/G/README.md) | 16 | 34 | 208 | 1 | 8.380 | 7.640 | 37.094 | 39.514 | 40.584 | 0.912× | 1.027× |
| Familiar | [R](applications/R/README.md) | 16 | 59 | 1845 | 1 | 6.849 | 6.185 | 32.928 | 38.988 | 40.785 | 0.903× | 1.046× |
| Familiar | [V](applications/V/README.md) | 16 | 39 | 58 | 1 | 6.973 | 7.044 | 34.735 | 38.570 | 37.441 | 1.010× | 0.971× |
| Familiar | [AA](applications/AA/README.md) | 16 | 32 | 272 | 1 | 5.955 | 6.567 | 32.995 | 36.082 | 39.416 | 1.103× | 1.092× |
| Familiar | [AE](applications/AE/README.md) | 16 | 45 | 35 | 7 | 6.729 | 6.316 | 33.453 | 38.820 | 37.117 | 0.939× | 0.956× |
| Familiar | [AM](applications/AM/README.md) | 16 | 77 | 682 | 2 | 5.909 | 6.346 | 30.068 | 37.773 | 36.076 | 1.074× | 0.955× |
| Familiar | [AN](applications/AN/README.md) | 16 | 34 | 324 | 1 | 6.974 | 6.804 | 32.968 | 36.496 | 38.520 | 0.976× | 1.055× |
| Familiar | [AS](applications/AS/README.md) | 16 | 42 | 82 | 1 | 6.610 | 5.953 | 33.780 | 48.936 | 42.589 | 0.901× | 0.870× |
| Familiar | [AY](applications/AY/README.md) | 16 | 39 | 102 | 4 | 5.938 | 6.094 | 32.020 | 38.174 | 38.467 | 1.026× | 1.008× |
| Familiar | [BD](applications/BD/README.md) | 16 | 31 | 342 | 4 | 7.538 | 7.758 | 34.025 | 38.871 | 40.158 | 1.029× | 1.033× |
| Familiar | [BH](applications/BH/README.md) | 16 | 41 | 256 | 2 | 7.388 | 8.306 | 38.738 | 39.983 | 39.943 | 1.124× | 0.999× |
| Familiar | [BJ](applications/BJ/README.md) | 16 | 32 | 155 | 1 | 7.214 | 7.976 | 35.502 | 40.417 | 38.324 | 1.106× | 0.948× |
| Familiar | [BO](applications/BO/README.md) | 16 | 59 | 236 | 3 | 6.476 | 6.735 | 41.493 | 39.172 | 39.057 | 1.040× | 0.997× |
| Familiar | [BP](applications/BP/README.md) | 16 | 55 | 140 | 1 | 7.560 | 7.027 | 34.630 | 40.724 | 37.873 | 0.930× | 0.930× |
| Familiar | [BQ](applications/BQ/README.md) | 16 | 32 | 162 | 1 | 7.473 | 9.507 | 38.460 | 40.024 | 40.114 | 1.272× | 1.002× |
| Familiar | [BT](applications/BT/README.md) | 1024 | 2159 | 2354 | 8 | 7.354 | 6.399 | 33.675 | 42.966 | 39.449 | 0.870× | 0.918× |
| Familiar | [BU](applications/BU/README.md) | 1024 | 1242 | 17825 | 17 | 6.265 | 6.638 | 32.476 | 39.424 | 42.461 | 1.060× | 1.077× |
| Familiar | [BW](applications/BW/README.md) | 1024 | 1556 | 9243 | 12 | 10.079 | 10.964 | 34.997 | 46.198 | 44.911 | 1.088× | 0.972× |
| Familiar | [BY](applications/BY/README.md) | 1024 | 2691 | 36056 | 16 | 7.721 | 9.651 | 35.775 | 45.316 | 56.349 | 1.250× | 1.243× |
| Familiar | [CI](applications/CI/README.md) | 1024 | 2780 | 31543 | 25 | 6.718 | 8.412 | 38.151 | 45.298 | 50.948 | 1.252× | 1.125× |
| Familiar | [CJ](applications/CJ/README.md) | 1024 | 1292 | 18531 | 3 | 9.780 | 6.631 | 34.638 | 48.801 | 52.499 | 0.678× | 1.076× |
| Familiar | [CO](applications/CO/README.md) | 1024 | 2141 | 2545 | 16 | 7.550 | 7.764 | 33.828 | 43.729 | 42.899 | 1.028× | 0.981× |
| Familiar | [CR](applications/CR/README.md) | 1024 | 2051 | 5841 | 12 | 6.563 | 6.426 | 34.135 | 40.533 | 41.493 | 0.979× | 1.024× |
| Familiar | [D](applications/D/README.md) | 1024 | 2175 | 26021 | 12 | 8.863 | 7.188 | 40.498 | 42.785 | 50.256 | 0.811× | 1.175× |
| Familiar | [G](applications/G/README.md) | 1024 | 1600 | 26509 | 43 | 7.672 | 8.536 | 36.096 | 42.237 | 46.651 | 1.113× | 1.104× |
| Familiar | [R](applications/R/README.md) | 1024 | 3233 | 51541 | 22 | 5.760 | 7.736 | 37.776 | 41.093 | 56.424 | 1.343× | 1.373× |
| Familiar | [V](applications/V/README.md) | 1024 | 2385 | 3126 | 6 | 5.682 | 6.257 | 31.268 | 40.092 | 38.934 | 1.101× | 0.971× |
| Familiar | [AA](applications/AA/README.md) | 1024 | 1387 | 24051 | 4 | 6.263 | 6.725 | 33.611 | 40.958 | 49.179 | 1.074× | 1.201× |
| Familiar | [AE](applications/AE/README.md) | 1024 | 1811 | 18808 | 128 | 6.719 | 6.952 | 31.954 | 38.632 | 42.805 | 1.035× | 1.108× |
| Familiar | [AM](applications/AM/README.md) | 1024 | 3107 | 75760 | 43 | 10.168 | 9.640 | 39.419 | 49.686 | 69.348 | 0.948× | 1.396× |
| Familiar | [AN](applications/AN/README.md) | 1024 | 1627 | 12217 | 18 | 7.558 | 7.562 | 34.952 | 42.249 | 45.297 | 1.001× | 1.072× |
| Familiar | [AS](applications/AS/README.md) | 1024 | 1689 | 23890 | 5 | 6.355 | 6.970 | 33.240 | 36.855 | 48.632 | 1.097× | 1.320× |
| Familiar | [AY](applications/AY/README.md) | 1024 | 1329 | 26623 | 38 | 8.087 | 7.503 | 33.075 | 40.076 | 50.730 | 0.928× | 1.266× |
| Familiar | [BD](applications/BD/README.md) | 1024 | 1590 | 60529 | 32 | 6.081 | 7.334 | 37.087 | 39.749 | 60.516 | 1.206× | 1.522× |
| Familiar | [BH](applications/BH/README.md) | 1024 | 2152 | 10918 | 32 | 8.518 | 7.902 | 38.877 | 50.434 | 46.430 | 0.928× | 0.921× |
| Familiar | [BJ](applications/BJ/README.md) | 1024 | 1445 | 13277 | 32 | 9.399 | 7.931 | 34.823 | 42.152 | 43.995 | 0.844× | 1.044× |
| Familiar | [BO](applications/BO/README.md) | 1024 | 1195 | 20554 | 4 | 8.460 | 9.016 | 38.001 | 44.682 | 51.392 | 1.066× | 1.150× |
| Familiar | [BP](applications/BP/README.md) | 1024 | 1678 | 23413 | 49 | 9.708 | 10.352 | 38.756 | 46.897 | 54.239 | 1.066× | 1.157× |
| Familiar | [BQ](applications/BQ/README.md) | 1024 | 2132 | 52671 | 14 | 8.714 | 7.690 | 39.786 | 43.035 | 53.734 | 0.883× | 1.249× |
| Familiar | [BT](applications/BT/README.md) | 8192 | 17229 | 18656 | 64 | 9.868 | 11.212 | 40.977 | 145.199 | 67.293 | 1.136× | 0.463× |
| Familiar | [BU](applications/BU/README.md) | 8192 | 9980 | 169850 | 129 | 12.715 | 9.016 | 45.596 | 47.865 | 110.164 | 0.709× | 2.302× |
| Familiar | [BW](applications/BW/README.md) | 8192 | 12674 | 94180 | 12 | 10.190 | 10.057 | 41.413 | 67.760 | 86.108 | 0.987× | 1.271× |
| Familiar | [BY](applications/BY/README.md) | 8192 | 21452 | 298905 | 16 | 12.216 | 20.470 | 42.579 | 170.185 | 198.191 | 1.676× | 1.165× |
| Familiar | [CI](applications/CI/README.md) | 8192 | 21651 | 252593 | 196 | 11.571 | 15.887 | 47.844 | 110.802 | 173.220 | 1.373× | 1.563× |
| Familiar | [CJ](applications/CJ/README.md) | 8192 | 8934 | 142001 | 4 | 12.717 | 11.131 | 46.336 | 53.971 | 93.935 | 0.875× | 1.740× |
| Familiar | [CO](applications/CO/README.md) | 8192 | 17021 | 19003 | 126 | 12.135 | 13.507 | 49.619 | 264.951 | 64.159 | 1.113× | 0.242× |
| Familiar | [CR](applications/CR/README.md) | 8192 | 16474 | 48659 | 12 | 12.290 | 16.550 | 45.737 | 131.811 | 72.505 | 1.347× | 0.550× |
| Familiar | [D](applications/D/README.md) | 8192 | 14572 | 194690 | 92 | 11.350 | 16.639 | 43.095 | 78.390 | 137.000 | 1.466× | 1.748× |
| Familiar | [G](applications/G/README.md) | 8192 | 12811 | 221755 | 455 | 16.650 | 14.480 | 41.062 | 69.734 | 130.656 | 0.870× | 1.874× |
| Familiar | [R](applications/R/README.md) | 8192 | 25837 | 423199 | 171 | 10.500 | 17.003 | 49.070 | 160.092 | 238.791 | 1.619× | 1.492× |
| Familiar | [V](applications/V/README.md) | 8192 | 19326 | 24527 | 6 | 11.985 | 13.146 | 43.065 | 291.239 | 63.565 | 1.097× | 0.218× |
| Familiar | [AA](applications/AA/README.md) | 8192 | 10899 | 362941 | 52 | 10.549 | 15.005 | 46.281 | 87.120 | 184.378 | 1.422× | 2.116× |
| Familiar | [AE](applications/AE/README.md) | 8192 | 14493 | 160956 | 1023 | 11.661 | 14.665 | 45.499 | 85.258 | 133.918 | 1.258× | 1.571× |
| Familiar | [AM](applications/AM/README.md) | 8192 | 24615 | 636759 | 339 | 10.328 | 17.373 | 45.748 | 428.951 | 261.350 | 1.682× | 0.609× |
| Familiar | [AN](applications/AN/README.md) | 8192 | 13095 | 111953 | 156 | 14.557 | 16.373 | 50.023 | 186.317 | 93.107 | 1.125× | 0.500× |
| Familiar | [AS](applications/AS/README.md) | 8192 | 10048 | 206111 | 9 | 9.287 | 15.467 | 44.269 | 65.990 | 171.908 | 1.665× | 2.605× |
| Familiar | [AY](applications/AY/README.md) | 8192 | 10173 | 190619 | 305 | 8.209 | 9.687 | 38.398 | 47.377 | 125.071 | 1.180× | 2.640× |
| Familiar | [BD](applications/BD/README.md) | 8192 | 12219 | 339856 | 90 | 12.772 | 21.791 | 45.096 | 153.451 | 185.687 | 1.706× | 1.210× |
| Familiar | [BH](applications/BH/README.md) | 8192 | 16973 | 89576 | 255 | 10.588 | 14.317 | 48.863 | 258.030 | 97.111 | 1.352× | 0.376× |
| Familiar | [BJ](applications/BJ/README.md) | 8192 | 11169 | 95682 | 256 | 10.028 | 11.713 | 46.502 | 50.733 | 79.039 | 1.168× | 1.558× |
| Familiar | [BO](applications/BO/README.md) | 8192 | 8585 | 206469 | 5 | 10.113 | 13.945 | 36.403 | 53.222 | 126.386 | 1.379× | 2.375× |
| Familiar | [BP](applications/BP/README.md) | 8192 | 11588 | 774757 | 171 | 10.728 | 17.664 | 42.186 | 59.276 | 343.080 | 1.646× | 5.788× |
| Familiar | [BQ](applications/BQ/README.md) | 8192 | 16521 | 413727 | 227 | 17.367 | 17.083 | 45.343 | 73.576 | 183.251 | 0.984× | 2.491× |

### Pass 2

| Set | Job | Size | Rows | Matches | Groups | C | E | P | S | Q | E/C | Q/S |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Reserved | [D](new/D/README.md) | 16 | 39 | 308 | 1 | 9.843 | 8.976 | 33.660 | 37.834 | 37.054 | 0.912× | 0.979× |
| Reserved | [G](new/G/README.md) | 16 | 52 | 384 | 1 | 10.165 | 8.380 | 34.093 | 39.727 | 39.392 | 0.824× | 0.992× |
| Reserved | [R](new/R/README.md) | 16 | 28 | 96 | 3 | 6.716 | 6.082 | 34.824 | 35.542 | 37.031 | 0.906× | 1.042× |
| Reserved | [V](new/V/README.md) | 16 | 37 | 61 | 9 | 6.611 | 6.441 | 32.817 | 34.353 | 36.790 | 0.974× | 1.071× |
| Reserved | [AA](new/AA/README.md) | 16 | 28 | 160 | 1 | 7.972 | 7.712 | 34.730 | 37.935 | 37.332 | 0.967× | 0.984× |
| Reserved | [AE](new/AE/README.md) | 16 | 41 | 384 | 9 | 8.275 | 7.573 | 35.428 | 37.696 | 38.974 | 0.915× | 1.034× |
| Reserved | [AM](new/AM/README.md) | 16 | 55 | 22 | 1 | 9.531 | 8.193 | 36.832 | 37.969 | 37.969 | 0.860× | 1.000× |
| Reserved | [AN](new/AN/README.md) | 16 | 35 | 42 | 2 | 9.048 | 9.146 | 37.149 | 39.667 | 41.343 | 1.011× | 1.042× |
| Reserved | [AS](new/AS/README.md) | 16 | 41 | 164 | 4 | 6.059 | 6.585 | 28.944 | 34.933 | 35.517 | 1.087× | 1.017× |
| Reserved | [AY](new/AY/README.md) | 16 | 27 | 144 | 1 | 8.301 | 9.074 | 36.816 | 38.492 | 38.000 | 1.093× | 0.987× |
| Reserved | [BD](new/BD/README.md) | 16 | 43 | 148 | 1 | 7.009 | 8.537 | 31.176 | 39.345 | 36.629 | 1.218× | 0.931× |
| Reserved | [BH](new/BH/README.md) | 16 | 25 | 64 | 1 | 6.735 | 6.329 | 39.045 | 41.021 | 35.254 | 0.940× | 0.859× |
| Reserved | [BJ](new/BJ/README.md) | 16 | 56 | 100 | 4 | 7.529 | 7.700 | 32.028 | 38.183 | 38.407 | 1.023× | 1.006× |
| Reserved | [BO](new/BO/README.md) | 16 | 61 | 508 | 2 | 8.639 | 7.239 | 33.003 | 36.851 | 37.977 | 0.838× | 1.031× |
| Reserved | [BP](new/BP/README.md) | 16 | 66 | 32 | 1 | 11.207 | 9.219 | 35.968 | 40.841 | 38.641 | 0.823× | 0.946× |
| Reserved | [BQ](new/BQ/README.md) | 16 | 48 | 144 | 1 | 5.674 | 6.234 | 29.825 | 36.791 | 39.360 | 1.099× | 1.070× |
| Reserved | [BT](new/BT/README.md) | 16 | 39 | 174 | 1 | 8.643 | 6.071 | 28.890 | 38.106 | 38.539 | 0.702× | 1.011× |
| Reserved | [BU](new/BU/README.md) | 16 | 32 | 152 | 1 | 7.229 | 7.546 | 35.550 | 37.489 | 38.807 | 1.044× | 1.035× |
| Reserved | [BW](new/BW/README.md) | 16 | 42 | 640 | 5 | 8.744 | 9.477 | 35.011 | 41.401 | 40.136 | 1.084× | 0.969× |
| Reserved | [BY](new/BY/README.md) | 16 | 46 | 128 | 1 | 8.441 | 7.780 | 34.387 | 37.685 | 36.131 | 0.922× | 0.959× |
| Reserved | [CI](new/CI/README.md) | 16 | 36 | 32 | 1 | 7.952 | 7.129 | 33.074 | 38.804 | 36.520 | 0.897× | 0.941× |
| Reserved | [CJ](new/CJ/README.md) | 16 | 47 | 432 | 1 | 8.854 | 9.395 | 35.488 | 37.624 | 42.146 | 1.061× | 1.120× |
| Reserved | [CO](new/CO/README.md) | 16 | 60 | 27 | 1 | 5.831 | 5.842 | 30.406 | 33.743 | 32.502 | 1.002× | 0.963× |
| Reserved | [CR](new/CR/README.md) | 16 | 54 | 336 | 1 | 6.174 | 6.187 | 31.104 | 34.756 | 34.175 | 1.002× | 0.983× |
| Reserved | [D](new/D/README.md) | 1024 | 2193 | 36464 | 6 | 8.565 | 6.666 | 34.144 | 41.191 | 48.339 | 0.778× | 1.174× |
| Reserved | [G](new/G/README.md) | 1024 | 2534 | 27152 | 10 | 9.317 | 9.770 | 35.800 | 41.575 | 51.900 | 1.049× | 1.248× |
| Reserved | [R](new/R/README.md) | 1024 | 1868 | 44844 | 185 | 8.235 | 10.390 | 36.067 | 38.738 | 54.709 | 1.262× | 1.412× |
| Reserved | [V](new/V/README.md) | 1024 | 1414 | 3830 | 10 | 8.195 | 8.239 | 34.698 | 38.364 | 39.235 | 1.005× | 1.023× |
| Reserved | [AA](new/AA/README.md) | 1024 | 1169 | 6056 | 22 | 9.644 | 6.713 | 33.037 | 37.050 | 40.678 | 0.696× | 1.098× |
| Reserved | [AE](new/AE/README.md) | 1024 | 1798 | 39857 | 139 | 11.408 | 9.743 | 37.669 | 40.511 | 50.920 | 0.854× | 1.257× |
| Reserved | [AM](new/AM/README.md) | 1024 | 1515 | 7036 | 4 | 8.245 | 8.826 | 33.331 | 38.989 | 41.070 | 1.070× | 1.053× |
| Reserved | [AN](new/AN/README.md) | 1024 | 2119 | 3014 | 9 | 8.406 | 8.584 | 34.270 | 40.371 | 40.974 | 1.021× | 1.015× |
| Reserved | [AS](new/AS/README.md) | 1024 | 2503 | 8439 | 17 | 8.283 | 9.103 | 37.871 | 42.536 | 41.989 | 1.099× | 0.987× |
| Reserved | [AY](new/AY/README.md) | 1024 | 1634 | 16386 | 13 | 8.210 | 7.111 | 32.317 | 35.267 | 41.928 | 0.866× | 1.189× |
| Reserved | [BD](new/BD/README.md) | 1024 | 1705 | 9961 | 11 | 9.924 | 8.915 | 34.715 | 39.605 | 44.653 | 0.898× | 1.127× |
| Reserved | [BH](new/BH/README.md) | 1024 | 1537 | 14605 | 8 | 8.059 | 7.746 | 35.510 | 38.814 | 44.334 | 0.961× | 1.142× |
| Reserved | [BJ](new/BJ/README.md) | 1024 | 1471 | 8795 | 174 | 8.453 | 7.941 | 30.619 | 40.035 | 40.095 | 0.939× | 1.001× |
| Reserved | [BO](new/BO/README.md) | 1024 | 2665 | 67144 | 3 | 9.155 | 8.915 | 31.452 | 43.772 | 53.915 | 0.974× | 1.232× |
| Reserved | [BP](new/BP/README.md) | 1024 | 1370 | 19675 | 3 | 9.401 | 9.700 | 34.303 | 39.277 | 44.578 | 1.032× | 1.135× |
| Reserved | [BQ](new/BQ/README.md) | 1024 | 1432 | 16496 | 10 | 8.941 | 10.892 | 36.718 | 40.088 | 43.765 | 1.218× | 1.092× |
| Reserved | [BT](new/BT/README.md) | 1024 | 1478 | 6429 | 14 | 8.451 | 7.726 | 36.309 | 37.578 | 40.937 | 0.914× | 1.089× |
| Reserved | [BU](new/BU/README.md) | 1024 | 1906 | 28607 | 29 | 7.721 | 8.972 | 36.693 | 40.738 | 43.093 | 1.162× | 1.058× |
| Reserved | [BW](new/BW/README.md) | 1024 | 1663 | 72009 | 7 | 7.052 | 11.203 | 35.600 | 42.796 | 54.895 | 1.589× | 1.283× |
| Reserved | [BY](new/BY/README.md) | 1024 | 2405 | 14632 | 68 | 6.392 | 8.475 | 35.221 | 51.092 | 43.771 | 1.326× | 0.857× |
| Reserved | [CI](new/CI/README.md) | 1024 | 2343 | 3417 | 11 | 6.482 | 6.037 | 32.210 | 41.310 | 40.022 | 0.931× | 0.969× |
| Reserved | [CJ](new/CJ/README.md) | 1024 | 1320 | 72770 | 6 | 8.329 | 6.814 | 31.622 | 38.433 | 54.998 | 0.818× | 1.431× |
| Reserved | [CO](new/CO/README.md) | 1024 | 2015 | 2017 | 5 | 9.603 | 9.120 | 38.856 | 44.595 | 40.962 | 0.950× | 0.919× |
| Reserved | [CR](new/CR/README.md) | 1024 | 2160 | 24207 | 10 | 8.567 | 11.367 | 33.844 | 42.333 | 51.077 | 1.327× | 1.207× |
| Reserved | [D](new/D/README.md) | 8192 | 17634 | 287956 | 96 | 11.545 | 14.926 | 49.845 | 56.180 | 136.096 | 1.293× | 2.423× |
| Reserved | [G](new/G/README.md) | 8192 | 20095 | 185096 | 108 | 17.702 | 15.681 | 40.903 | 89.933 | 140.714 | 0.886× | 1.565× |
| Reserved | [R](new/R/README.md) | 8192 | 14514 | 264318 | 1503 | 10.941 | 16.321 | 50.222 | 54.130 | 157.377 | 1.492× | 2.907× |
| Reserved | [V](new/V/README.md) | 8192 | 11243 | 30768 | 10 | 10.037 | 9.053 | 35.199 | 50.451 | 58.654 | 0.902× | 1.163× |
| Reserved | [AA](new/AA/README.md) | 8192 | 8803 | 80136 | 11 | 8.062 | 11.038 | 33.914 | 50.110 | 73.427 | 1.369× | 1.465× |
| Reserved | [AE](new/AE/README.md) | 8192 | 14128 | 266679 | 1108 | 12.182 | 14.480 | 42.849 | 58.901 | 147.052 | 1.189× | 2.497× |
| Reserved | [AM](new/AM/README.md) | 8192 | 11865 | 60402 | 31 | 11.696 | 13.328 | 43.396 | 63.339 | 67.246 | 1.139× | 1.062× |
| Reserved | [AN](new/AN/README.md) | 8192 | 16623 | 25178 | 9 | 6.852 | 9.172 | 34.463 | 55.990 | 59.580 | 1.339× | 1.064× |
| Reserved | [AS](new/AS/README.md) | 8192 | 20294 | 76919 | 43 | 14.330 | 12.751 | 48.801 | 109.025 | 87.088 | 0.890× | 0.799× |
| Reserved | [AY](new/AY/README.md) | 8192 | 12998 | 153260 | 101 | 11.684 | 11.224 | 36.904 | 50.694 | 100.631 | 0.961× | 1.985× |
| Reserved | [BD](new/BD/README.md) | 8192 | 12063 | 84824 | 86 | 11.220 | 12.005 | 40.295 | 49.288 | 77.015 | 1.070× | 1.563× |
| Reserved | [BH](new/BH/README.md) | 8192 | 10509 | 130297 | 12 | 11.303 | 12.763 | 40.674 | 53.162 | 83.534 | 1.129× | 1.571× |
| Reserved | [BJ](new/BJ/README.md) | 8192 | 11183 | 68505 | 1369 | 10.269 | 12.514 | 41.761 | 55.202 | 76.416 | 1.219× | 1.384× |
| Reserved | [BO](new/BO/README.md) | 8192 | 16521 | 529927 | 3 | 12.126 | 14.545 | 48.278 | 107.310 | 188.257 | 1.199× | 1.754× |
| Reserved | [BP](new/BP/README.md) | 8192 | 10365 | 125803 | 6 | 10.066 | 13.996 | 37.846 | 57.203 | 90.574 | 1.390× | 1.583× |
| Reserved | [BQ](new/BQ/README.md) | 8192 | 11159 | 167460 | 71 | 18.188 | 12.511 | 41.699 | 142.204 | 93.406 | 0.688× | 0.657× |
| Reserved | [BT](new/BT/README.md) | 8192 | 11278 | 70164 | 16 | 13.333 | 13.834 | 39.668 | 165.431 | 78.195 | 1.038× | 0.473× |
| Reserved | [BU](new/BU/README.md) | 8192 | 15170 | 234714 | 228 | 10.535 | 13.132 | 38.896 | 62.588 | 125.414 | 1.247× | 2.004× |
| Reserved | [BW](new/BW/README.md) | 8192 | 11685 | 500377 | 7 | 11.448 | 15.131 | 43.148 | 56.188 | 178.800 | 1.322× | 3.182× |
| Reserved | [BY](new/BY/README.md) | 8192 | 18931 | 89303 | 546 | 12.061 | 12.905 | 41.698 | 784.836 | 94.392 | 1.070× | 0.120× |
| Reserved | [CI](new/CI/README.md) | 8192 | 18748 | 30507 | 86 | 10.291 | 8.975 | 40.779 | 60.191 | 67.033 | 0.872× | 1.114× |
| Reserved | [CJ](new/CJ/README.md) | 8192 | 9033 | 523325 | 18 | 12.044 | 14.380 | 50.291 | 48.990 | 170.315 | 1.194× | 3.477× |
| Reserved | [CO](new/CO/README.md) | 8192 | 15725 | 15766 | 35 | 10.218 | 13.120 | 46.282 | 202.482 | 61.977 | 1.284× | 0.306× |
| Reserved | [CR](new/CR/README.md) | 8192 | 17098 | 176239 | 75 | 17.751 | 14.139 | 45.878 | 63.776 | 123.607 | 0.797× | 1.938× |
| Familiar | [BT](applications/BT/README.md) | 16 | 35 | 33 | 1 | 7.208 | 8.691 | 36.537 | 38.947 | 39.596 | 1.206× | 1.017× |
| Familiar | [BU](applications/BU/README.md) | 16 | 34 | 160 | 2 | 6.860 | 7.172 | 31.395 | 34.823 | 34.755 | 1.046× | 0.998× |
| Familiar | [BW](applications/BW/README.md) | 16 | 32 | 192 | 1 | 7.586 | 7.800 | 32.640 | 36.044 | 37.230 | 1.028× | 1.033× |
| Familiar | [BY](applications/BY/README.md) | 16 | 42 | 252 | 4 | 7.996 | 8.301 | 33.604 | 36.356 | 38.777 | 1.038× | 1.067× |
| Familiar | [CI](applications/CI/README.md) | 16 | 50 | 1004 | 1 | 6.353 | 6.124 | 32.949 | 37.987 | 35.912 | 0.964× | 0.945× |
| Familiar | [CJ](applications/CJ/README.md) | 16 | 46 | 208 | 2 | 7.143 | 8.508 | 33.779 | 35.638 | 36.835 | 1.191× | 1.034× |
| Familiar | [CO](applications/CO/README.md) | 16 | 34 | 21 | 1 | 6.319 | 7.461 | 34.696 | 35.518 | 33.647 | 1.181× | 0.947× |
| Familiar | [CR](applications/CR/README.md) | 16 | 32 | 73 | 2 | 7.193 | 8.776 | 31.788 | 33.066 | 34.706 | 1.220× | 1.050× |
| Familiar | [D](applications/D/README.md) | 16 | 43 | 294 | 1 | 8.019 | 7.935 | 33.688 | 38.528 | 36.970 | 0.990× | 0.960× |
| Familiar | [G](applications/G/README.md) | 16 | 34 | 208 | 1 | 6.186 | 6.956 | 30.475 | 36.756 | 33.992 | 1.124× | 0.925× |
| Familiar | [R](applications/R/README.md) | 16 | 59 | 1845 | 1 | 9.282 | 8.353 | 33.738 | 39.185 | 40.598 | 0.900× | 1.036× |
| Familiar | [V](applications/V/README.md) | 16 | 39 | 58 | 1 | 7.571 | 6.942 | 32.923 | 37.810 | 39.698 | 0.917× | 1.050× |
| Familiar | [AA](applications/AA/README.md) | 16 | 32 | 272 | 1 | 7.557 | 7.867 | 33.796 | 37.942 | 37.633 | 1.041× | 0.992× |
| Familiar | [AE](applications/AE/README.md) | 16 | 45 | 35 | 7 | 6.241 | 7.695 | 29.505 | 36.634 | 33.674 | 1.233× | 0.919× |
| Familiar | [AM](applications/AM/README.md) | 16 | 77 | 682 | 2 | 7.917 | 8.068 | 33.819 | 39.142 | 37.294 | 1.019× | 0.953× |
| Familiar | [AN](applications/AN/README.md) | 16 | 34 | 324 | 1 | 11.078 | 9.418 | 35.109 | 41.500 | 37.282 | 0.850× | 0.898× |
| Familiar | [AS](applications/AS/README.md) | 16 | 42 | 82 | 1 | 8.244 | 8.874 | 34.766 | 39.361 | 37.707 | 1.076× | 0.958× |
| Familiar | [AY](applications/AY/README.md) | 16 | 39 | 102 | 4 | 9.123 | 8.561 | 33.922 | 38.958 | 39.093 | 0.938× | 1.003× |
| Familiar | [BD](applications/BD/README.md) | 16 | 31 | 342 | 4 | 6.803 | 7.002 | 34.562 | 38.186 | 36.241 | 1.029× | 0.949× |
| Familiar | [BH](applications/BH/README.md) | 16 | 41 | 256 | 2 | 8.671 | 8.113 | 33.691 | 34.594 | 37.907 | 0.936× | 1.096× |
| Familiar | [BJ](applications/BJ/README.md) | 16 | 32 | 155 | 1 | 7.327 | 10.360 | 34.733 | 38.707 | 36.825 | 1.414× | 0.951× |
| Familiar | [BO](applications/BO/README.md) | 16 | 59 | 236 | 3 | 8.458 | 9.098 | 34.551 | 39.229 | 39.536 | 1.076× | 1.008× |
| Familiar | [BP](applications/BP/README.md) | 16 | 55 | 140 | 1 | 7.959 | 8.843 | 32.518 | 34.648 | 35.067 | 1.111× | 1.012× |
| Familiar | [BQ](applications/BQ/README.md) | 16 | 32 | 162 | 1 | 6.171 | 7.512 | 29.159 | 34.207 | 34.859 | 1.217× | 1.019× |
| Familiar | [BT](applications/BT/README.md) | 1024 | 2159 | 2354 | 8 | 8.699 | 9.328 | 35.791 | 41.454 | 41.300 | 1.072× | 0.996× |
| Familiar | [BU](applications/BU/README.md) | 1024 | 1242 | 17825 | 17 | 9.954 | 10.988 | 35.262 | 39.618 | 46.875 | 1.104× | 1.183× |
| Familiar | [BW](applications/BW/README.md) | 1024 | 1556 | 9243 | 12 | 8.316 | 8.051 | 30.573 | 37.693 | 37.359 | 0.968× | 0.991× |
| Familiar | [BY](applications/BY/README.md) | 1024 | 2691 | 36056 | 16 | 9.175 | 8.040 | 36.785 | 41.627 | 55.998 | 0.876× | 1.345× |
| Familiar | [CI](applications/CI/README.md) | 1024 | 2780 | 31543 | 25 | 8.569 | 10.511 | 36.425 | 43.362 | 51.705 | 1.227× | 1.192× |
| Familiar | [CJ](applications/CJ/README.md) | 1024 | 1292 | 18531 | 3 | 8.286 | 7.134 | 32.318 | 37.428 | 42.118 | 0.861× | 1.125× |
| Familiar | [CO](applications/CO/README.md) | 1024 | 2141 | 2545 | 16 | 8.228 | 9.955 | 35.846 | 47.848 | 39.718 | 1.210× | 0.830× |
| Familiar | [CR](applications/CR/README.md) | 1024 | 2051 | 5841 | 12 | 9.392 | 8.513 | 35.468 | 41.856 | 44.889 | 0.906× | 1.072× |
| Familiar | [D](applications/D/README.md) | 1024 | 2175 | 26021 | 12 | 9.096 | 10.293 | 38.363 | 41.089 | 48.384 | 1.132× | 1.178× |
| Familiar | [G](applications/G/README.md) | 1024 | 1600 | 26509 | 43 | 8.923 | 7.659 | 33.464 | 39.912 | 44.291 | 0.858× | 1.110× |
| Familiar | [R](applications/R/README.md) | 1024 | 3233 | 51541 | 22 | 8.422 | 8.266 | 34.905 | 41.850 | 59.760 | 0.981× | 1.428× |
| Familiar | [V](applications/V/README.md) | 1024 | 2385 | 3126 | 6 | 9.720 | 8.895 | 37.130 | 43.165 | 39.376 | 0.915× | 0.912× |
| Familiar | [AA](applications/AA/README.md) | 1024 | 1387 | 24051 | 4 | 7.112 | 7.924 | 33.440 | 38.930 | 44.126 | 1.114× | 1.133× |
| Familiar | [AE](applications/AE/README.md) | 1024 | 1811 | 18808 | 128 | 8.786 | 7.609 | 36.033 | 39.519 | 42.708 | 0.866× | 1.081× |
| Familiar | [AM](applications/AM/README.md) | 1024 | 3107 | 75760 | 43 | 14.237 | 12.104 | 38.048 | 51.103 | 70.480 | 0.850× | 1.379× |
| Familiar | [AN](applications/AN/README.md) | 1024 | 1627 | 12217 | 18 | 7.242 | 7.061 | 31.026 | 38.121 | 39.457 | 0.975× | 1.035× |
| Familiar | [AS](applications/AS/README.md) | 1024 | 1689 | 23890 | 5 | 11.099 | 9.762 | 42.270 | 38.976 | 49.680 | 0.880× | 1.275× |
| Familiar | [AY](applications/AY/README.md) | 1024 | 1329 | 26623 | 38 | 9.154 | 12.486 | 41.442 | 38.492 | 48.569 | 1.364× | 1.262× |
| Familiar | [BD](applications/BD/README.md) | 1024 | 1590 | 60529 | 32 | 7.512 | 7.095 | 32.636 | 36.232 | 53.685 | 0.944× | 1.482× |
| Familiar | [BH](applications/BH/README.md) | 1024 | 2152 | 10918 | 32 | 11.479 | 7.629 | 32.570 | 43.024 | 43.079 | 0.665× | 1.001× |
| Familiar | [BJ](applications/BJ/README.md) | 1024 | 1445 | 13277 | 32 | 5.936 | 7.420 | 35.173 | 41.139 | 40.789 | 1.250× | 0.992× |
| Familiar | [BO](applications/BO/README.md) | 1024 | 1195 | 20554 | 4 | 9.245 | 8.829 | 33.850 | 39.584 | 50.241 | 0.955× | 1.269× |
| Familiar | [BP](applications/BP/README.md) | 1024 | 1678 | 23413 | 49 | 7.536 | 7.913 | 33.757 | 38.568 | 45.847 | 1.050× | 1.189× |
| Familiar | [BQ](applications/BQ/README.md) | 1024 | 2132 | 52671 | 14 | 7.884 | 9.813 | 37.240 | 40.037 | 51.197 | 1.245× | 1.279× |
| Familiar | [BT](applications/BT/README.md) | 8192 | 17229 | 18656 | 64 | 10.697 | 15.932 | 44.741 | 137.216 | 63.330 | 1.489× | 0.462× |
| Familiar | [BU](applications/BU/README.md) | 8192 | 9980 | 169850 | 129 | 10.204 | 13.513 | 33.871 | 44.113 | 96.795 | 1.324× | 2.194× |
| Familiar | [BW](applications/BW/README.md) | 8192 | 12674 | 94180 | 12 | 11.427 | 14.099 | 39.246 | 63.575 | 82.815 | 1.234× | 1.303× |
| Familiar | [BY](applications/BY/README.md) | 8192 | 21452 | 298905 | 16 | 17.809 | 16.674 | 51.052 | 154.591 | 196.751 | 0.936× | 1.273× |
| Familiar | [CI](applications/CI/README.md) | 8192 | 21651 | 252593 | 196 | 11.667 | 17.868 | 44.141 | 100.409 | 155.341 | 1.532× | 1.547× |
| Familiar | [CJ](applications/CJ/README.md) | 8192 | 8934 | 142001 | 4 | 10.656 | 12.411 | 41.216 | 55.259 | 90.661 | 1.165× | 1.641× |
| Familiar | [CO](applications/CO/README.md) | 8192 | 17021 | 19003 | 126 | 12.878 | 15.217 | 45.764 | 248.209 | 65.440 | 1.182× | 0.264× |
| Familiar | [CR](applications/CR/README.md) | 8192 | 16474 | 48659 | 12 | 11.495 | 10.886 | 39.070 | 127.410 | 68.754 | 0.947× | 0.540× |
| Familiar | [D](applications/D/README.md) | 8192 | 14572 | 194690 | 92 | 15.254 | 16.273 | 45.299 | 76.925 | 130.944 | 1.067× | 1.702× |
| Familiar | [G](applications/G/README.md) | 8192 | 12811 | 221755 | 455 | 12.243 | 13.168 | 47.246 | 69.553 | 118.528 | 1.076× | 1.704× |
| Familiar | [R](applications/R/README.md) | 8192 | 25837 | 423199 | 171 | 10.544 | 18.288 | 54.849 | 153.457 | 228.293 | 1.734× | 1.488× |
| Familiar | [V](applications/V/README.md) | 8192 | 19326 | 24527 | 6 | 12.479 | 13.684 | 47.379 | 289.813 | 74.147 | 1.097× | 0.256× |
| Familiar | [AA](applications/AA/README.md) | 8192 | 10899 | 362941 | 52 | 15.562 | 18.276 | 45.172 | 82.870 | 177.282 | 1.174× | 2.139× |
| Familiar | [AE](applications/AE/README.md) | 8192 | 14493 | 160956 | 1023 | 11.185 | 12.703 | 37.685 | 79.012 | 124.259 | 1.136× | 1.573× |
| Familiar | [AM](applications/AM/README.md) | 8192 | 24615 | 636759 | 339 | 10.937 | 18.912 | 44.608 | 410.057 | 261.599 | 1.729× | 0.638× |
| Familiar | [AN](applications/AN/README.md) | 8192 | 13095 | 111953 | 156 | 8.444 | 13.907 | 50.942 | 175.498 | 89.771 | 1.647× | 0.512× |
| Familiar | [AS](applications/AS/README.md) | 8192 | 10048 | 206111 | 9 | 7.840 | 14.826 | 40.855 | 53.584 | 162.683 | 1.891× | 3.036× |
| Familiar | [AY](applications/AY/README.md) | 8192 | 10173 | 190619 | 305 | 13.951 | 12.892 | 42.479 | 53.932 | 113.764 | 0.924× | 2.109× |
| Familiar | [BD](applications/BD/README.md) | 8192 | 12219 | 339856 | 90 | 11.735 | 15.814 | 47.847 | 139.171 | 175.309 | 1.348× | 1.260× |
| Familiar | [BH](applications/BH/README.md) | 8192 | 16973 | 89576 | 255 | 11.480 | 15.953 | 41.746 | 242.359 | 85.800 | 1.390× | 0.354× |
| Familiar | [BJ](applications/BJ/README.md) | 8192 | 11169 | 95682 | 256 | 11.138 | 10.305 | 38.717 | 52.695 | 76.290 | 0.925× | 1.448× |
| Familiar | [BO](applications/BO/README.md) | 8192 | 8585 | 206469 | 5 | 10.947 | 16.125 | 45.259 | 55.140 | 121.981 | 1.473× | 2.212× |
| Familiar | [BP](applications/BP/README.md) | 8192 | 11588 | 774757 | 171 | 11.460 | 18.894 | 41.649 | 59.631 | 330.268 | 1.649× | 5.539× |
| Familiar | [BQ](applications/BQ/README.md) | 8192 | 16521 | 413727 | 227 | 16.233 | 15.056 | 46.947 | 69.921 | 185.942 | 0.927× | 2.659× |
