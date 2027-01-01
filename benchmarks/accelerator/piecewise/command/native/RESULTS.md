# Matched native launches

[Plan](PLAN.md) · [Method](README.md) · [First pass](measurements/pass-1.jsonl) · [Second pass](measurements/pass-2.jsonl)

Curve took 1.015× and 1.020× as long overall as the tailored Go program. The latter missed the planned improvement threshold. Relative to Curve with a single Go scheduler processor the factors were 1.018× and 1.042×. The single-processor setting missed the threshold.

Each factor divides the sum of Curve medians by the sum for the comparison method. Above one favors the comparison method. Times are the mean of the job medians in milliseconds. Wins count jobs where the comparison method took less time.

| Pass | Seed set | Positions | Jobs | Comparison | Curve ms | Other ms | Ratio | Wins | Ties | Losses | Low | High |
| ---: | --- | --- | ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | Both | Both | 96 | Tailored | 8.499 | 8.372 | 1.015× | 58 | 0 | 38 | 0.820× | 1.216× |
| 1 | Both | Both | 96 | One | 8.499 | 8.345 | 1.018× | 58 | 0 | 38 | 0.749× | 1.296× |
| 1 | Both | 8 | 48 | Tailored | 8.584 | 8.462 | 1.015× | 32 | 0 | 16 | 0.820× | 1.181× |
| 1 | Both | 8 | 48 | One | 8.584 | 8.424 | 1.019× | 28 | 0 | 20 | 0.749× | 1.207× |
| 1 | Both | 200000 | 48 | Tailored | 8.414 | 8.283 | 1.016× | 26 | 0 | 22 | 0.896× | 1.216× |
| 1 | Both | 200000 | 48 | One | 8.414 | 8.267 | 1.018× | 30 | 0 | 18 | 0.876× | 1.296× |
| 1 | Earlier | 8 | 24 | Tailored | 8.734 | 8.536 | 1.023× | 17 | 0 | 7 | 0.871× | 1.181× |
| 1 | Earlier | 8 | 24 | One | 8.734 | 8.517 | 1.026× | 16 | 0 | 8 | 0.911× | 1.178× |
| 1 | Earlier | 200000 | 24 | Tailored | 8.349 | 8.295 | 1.007× | 13 | 0 | 11 | 0.896× | 1.142× |
| 1 | Earlier | 200000 | 24 | One | 8.349 | 8.293 | 1.007× | 14 | 0 | 10 | 0.876× | 1.137× |
| 1 | Another | 8 | 24 | Tailored | 8.435 | 8.388 | 1.006× | 15 | 0 | 9 | 0.820× | 1.131× |
| 1 | Another | 8 | 24 | One | 8.435 | 8.331 | 1.012× | 12 | 0 | 12 | 0.749× | 1.207× |
| 1 | Another | 200000 | 24 | Tailored | 8.478 | 8.270 | 1.025× | 13 | 0 | 11 | 0.916× | 1.216× |
| 1 | Another | 200000 | 24 | One | 8.478 | 8.241 | 1.029× | 16 | 0 | 8 | 0.917× | 1.296× |
| 2 | Both | Both | 96 | Tailored | 9.042 | 8.868 | 1.020× | 59 | 0 | 37 | 0.660× | 1.377× |
| 2 | Both | Both | 96 | One | 9.042 | 8.680 | 1.042× | 61 | 0 | 35 | 0.811× | 1.568× |
| 2 | Both | 8 | 48 | Tailored | 9.366 | 8.987 | 1.042× | 31 | 0 | 17 | 0.916× | 1.377× |
| 2 | Both | 8 | 48 | One | 9.366 | 8.853 | 1.058× | 29 | 0 | 19 | 0.915× | 1.568× |
| 2 | Both | 200000 | 48 | Tailored | 8.718 | 8.749 | 0.997× | 28 | 0 | 20 | 0.660× | 1.160× |
| 2 | Both | 200000 | 48 | One | 8.718 | 8.506 | 1.025× | 32 | 0 | 16 | 0.811× | 1.498× |
| 2 | Earlier | 8 | 24 | Tailored | 9.431 | 9.041 | 1.043× | 17 | 0 | 7 | 0.916× | 1.377× |
| 2 | Earlier | 8 | 24 | One | 9.431 | 8.909 | 1.059× | 15 | 0 | 9 | 0.915× | 1.359× |
| 2 | Earlier | 200000 | 24 | Tailored | 8.578 | 8.381 | 1.024× | 14 | 0 | 10 | 0.809× | 1.160× |
| 2 | Earlier | 200000 | 24 | One | 8.578 | 8.246 | 1.040× | 17 | 0 | 7 | 0.820× | 1.498× |
| 2 | Another | 8 | 24 | Tailored | 9.300 | 8.932 | 1.041× | 14 | 0 | 10 | 0.917× | 1.344× |
| 2 | Another | 8 | 24 | One | 9.300 | 8.798 | 1.057× | 14 | 0 | 10 | 0.919× | 1.568× |
| 2 | Another | 200000 | 24 | Tailored | 8.859 | 9.117 | 0.972× | 14 | 0 | 10 | 0.660× | 1.134× |
| 2 | Another | 200000 | 24 | One | 8.859 | 8.767 | 1.010× | 15 | 0 | 9 | 0.811× | 1.323× |

## How much time is left without the calculation?

Read uses the tailored program to load the JSON and print just the length. It is a diagnostic. Subtracting these times cannot isolate computation because the paths, formatting and launch noise also differ.

| Pass | Curve ms | Tailored ms | One ms | Read ms |
| ---: | ---: | ---: | ---: | ---: |
| 1 | 8.499 | 8.372 | 8.345 | 8.300 |
| 2 | 9.042 | 8.868 | 8.680 | 8.710 |

The 3,840 new processes returned 2,880 exact totals and 960 lengths. Each pass used the same two prebuilt executables and 96 jobs from 24 applications with two seeds and two sizes. Five shuffled blocks ran per job. The second pass reversed job and method order. The parent controller used CPython 3.13 and 3.15 on one Apple Silicon Mac. The timer includes starting the program, opening the prepared file, calculating, output capture and exit. The executables had already run and the file cache may be warm.
