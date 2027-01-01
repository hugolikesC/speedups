# An extra degree for a charge over a rounded line

[Problem and ranking rule](PLAN.md) · [Source](solvers) · [Independent reference](oracle.py) · [Raw measurements](measurements)

[BW](solvers/BW/solver.py) had the lowest sum of the 96 initial medians in the first pass. On the other 96 inputs it averaged 29.45 and 30.13 microseconds. The independent interpolation reference took 20.00× and 20.02× as long. This is a comparison with a checker. The next-best arithmetic methods were close, and [R](solvers/R/solver.py) had a slightly lower average on the transfer set in both passes.

The selected method carries a cubic first difference in the rounded quantity. Taking a difference reduces degree by one. Summing that difference over the positions in a missing strip raises the degree by one again. Swapping axes turns the correction into another floor sum with a smaller denominator. A common integer scale of 12 keeps all the intermediate steps exact. The formula also handles negative shifts, decreasing schedules and empty ranges.

The two passes used CPython 3.13.18 and 3.15.3 on one Apple Silicon Mac. They reverse orders and use seven blocks per job. Importing, checking the answer and preparing coefficients are outside the clock. A paired comparison of full applications has a different timing boundary.

## Transfer by shape

Each group averages 16 per-job medians in microseconds. Ratios above one favor BW.

| Pass | Shape | Reference | BW | Ratio | Wins / ties / losses | Low | High |
| ---: | --- | ---: | ---: | ---: | --- | ---: | ---: |
| 1 | small divisors | 185.672 | 8.820 | 21.051× | 16 / 0 / 0 | 13.680× | 37.253× |
| 1 | dense | 749.474 | 45.448 | 16.491× | 16 / 0 / 0 | 14.115× | 51.778× |
| 1 | one term | 559.375 | 34.969 | 15.996× | 16 / 0 / 0 | 13.969× | 58.862× |
| 1 | long chain | 1722.726 | 73.883 | 23.317× | 16 / 0 / 0 | 20.994× | 37.556× |
| 1 | flat | 81.828 | 1.726 | 47.395× | 16 / 0 / 0 | 26.667× | 119.111× |
| 1 | primitive | 235.062 | 11.851 | 19.834× | 16 / 0 / 0 | 13.495× | 72.315× |
| 2 | small divisors | 184.588 | 9.737 | 18.958× | 16 / 0 / 0 | 11.069× | 37.593× |
| 2 | dense | 764.299 | 45.393 | 16.837× | 16 / 0 / 0 | 14.356× | 47.133× |
| 2 | one term | 563.914 | 35.138 | 16.049× | 16 / 0 / 0 | 13.470× | 54.965× |
| 2 | long chain | 1788.891 | 76.068 | 23.517× | 16 / 0 / 0 | 20.917× | 32.829× |
| 2 | flat | 82.185 | 1.940 | 42.362× | 16 / 0 / 0 | 26.145× | 104.791× |
| 2 | primitive | 234.779 | 12.500 | 18.782× | 16 / 0 / 0 | 12.111× | 65.599× |

## Full ranking

The columns average per-job medians in microseconds. The winner was fixed by the first column of times.

| Method | Initial 1 | Initial 2 | Transfer 1 | Transfer 2 |
| --- | ---: | ---: | ---: | ---: |
| [BW](solvers/BW/solver.py) | 32.524 | 33.831 | 29.450 | 30.129 |
| [R](solvers/R/solver.py) | 32.671 | 33.758 | 29.298 | 29.962 |
| [BD](solvers/BD/solver.py) | 33.858 | 34.905 | 30.136 | 30.976 |
| [AM](solvers/AM/solver.py) | 34.703 | 35.760 | 31.399 | 31.883 |
| [BT](solvers/BT/solver.py) | 34.769 | 35.563 | 30.969 | 31.521 |
| [G](solvers/G/solver.py) | 34.907 | 36.040 | 31.286 | 32.353 |
| [BQ](solvers/BQ/solver.py) | 35.035 | 36.459 | 31.446 | 32.671 |
| [AY](solvers/AY/solver.py) | 35.362 | 36.265 | 31.660 | 32.414 |
| [CO](solvers/CO/solver.py) | 35.646 | 36.106 | 31.678 | 32.367 |
| [BP](solvers/BP/solver.py) | 35.905 | 37.792 | 32.605 | 33.648 |
| [AE](solvers/AE/solver.py) | 36.252 | 37.350 | 32.193 | 33.330 |
| [D](solvers/D/solver.py) | 36.460 | 37.427 | 32.611 | 33.284 |
| [AS](solvers/AS/solver.py) | 36.513 | 37.641 | 32.906 | 33.621 |
| [BY](solvers/BY/solver.py) | 36.670 | 37.587 | 32.801 | 33.563 |
| [BU](solvers/BU/solver.py) | 36.757 | 37.883 | 32.660 | 33.701 |
| [CR](solvers/CR/solver.py) | 36.841 | 37.753 | 32.807 | 33.421 |
| [BO](solvers/BO/solver.py) | 36.974 | 38.391 | 33.180 | 34.451 |
| [BH](solvers/BH/solver.py) | 37.049 | 38.420 | 33.369 | 34.559 |
| [CJ](solvers/CJ/solver.py) | 38.011 | 38.997 | 34.255 | 34.787 |
| [AN](solvers/AN/solver.py) | 38.434 | 39.114 | 34.226 | 34.638 |
| [AA](solvers/AA/solver.py) | 38.568 | 39.441 | 34.165 | 35.119 |
| [CI](solvers/CI/solver.py) | 38.714 | 39.599 | 34.946 | 35.392 |
| [BJ](solvers/BJ/solver.py) | 38.872 | 39.046 | 34.819 | 34.920 |
| [V](solvers/V/solver.py) | 39.739 | 40.601 | 35.441 | 35.921 |
| [Reference](oracle.py) | 646.311 | 656.655 | 589.023 | 603.109 |

## What we verified

Each candidate matched 75 single-term results, 540 small schedules, 96 periodic totals, 72 endpoints of large consecutive lengths and 660 [paired-floor controls](../control.py). All 67,200 timed calls agreed with their expected integer. Passing a finite test set does not prove equivalence for all possible inputs.

## Run the comparison

Use a trusted repository checkout and Python 3.10 or newer. Run the following in this directory. The replay checks input fingerprints, reconstructed reference answers and timing dimensions. Use two separate paths for new measurements.

```sh
python3 -IBS -bb trials.py screen
python3 -IBS -bb audit.py verify
work=$(mktemp -d)
python3.13 -IBS -bb trials.py record --turn 1 --dest "$work/one.jsonl"
python3.15 -IBS -bb trials.py record --turn 2 --dest "$work/two.jsonl"
```
