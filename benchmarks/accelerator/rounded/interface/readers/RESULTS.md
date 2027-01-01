# Reading a rounded expression without a general parse

[Plan](PLAN.md) · [Timings](measurements) · [Screen](screen.py) · [Cross-check](extra.py)

Method [BQ](solvers/BQ/reader.py) led on the initial inputs. It met the translation target. On 144 other application formulas, the original reader took 2.546× and 2.668× as long. Times include the parameter checks, translation and general fallback on a miss. They exclude importing Python code, computing the total and formatting the answer.

Passes one and two used CPython 3.13 and 3.15 on one Apple Silicon machine. The second reversed the job and method orders. Each time is the mean of per-job medians across nine blocks. Ratios above one favor the selected reader.

| Pass | Inputs | Original µs | Selected µs | Ratio | Wins | Ties | Losses | Low | High |
| ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | initial | 54.937 | 21.574 | 2.546× | 72 | 0 | 0 | 2.418× | 2.700× |
| 1 | transfer | 48.894 | 19.203 | 2.546× | 144 | 0 | 0 | 2.375× | 2.794× |
| 2 | initial | 54.220 | 20.541 | 2.640× | 72 | 0 | 0 | 2.440× | 3.045× |
| 2 | transfer | 48.119 | 18.035 | 2.668× | 144 | 0 | 0 | 2.455× | 3.170× |

## All candidates

Direct counts include only instances where the candidate produced a complete tuple. A fallback uses the original reader after a partial attempt. The timing columns are mean microseconds per job.

| Reader | Direct of 72 | Direct of 144 | Initial 1 | Initial 2 | Transfer 1 | Transfer 2 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| [BQ](solvers/BQ/reader.py) | 72 | 144 | 21.574 | 20.541 | 19.203 | 18.035 |
| [BT](solvers/BT/reader.py) | 72 | 144 | 21.738 | 20.583 | 19.287 | 18.304 |
| [CO](solvers/CO/reader.py) | 72 | 144 | 22.426 | 21.470 | 19.989 | 19.118 |
| [AM](solvers/AM/reader.py) | 72 | 144 | 22.471 | 21.582 | 19.935 | 19.000 |
| [CJ](solvers/CJ/reader.py) | 72 | 144 | 22.565 | 21.499 | 20.044 | 19.003 |
| [D](solvers/D/reader.py) | 72 | 144 | 22.835 | 21.965 | 20.415 | 19.549 |
| [BJ](solvers/BJ/reader.py) | 72 | 144 | 22.956 | 22.163 | 20.453 | 19.604 |
| [AN](solvers/AN/reader.py) | 72 | 144 | 23.148 | 22.128 | 20.738 | 19.713 |
| [G](solvers/G/reader.py) | 72 | 144 | 23.207 | 22.035 | 20.579 | 19.391 |
| [BP](solvers/BP/reader.py) | 72 | 144 | 23.327 | 21.884 | 20.705 | 19.356 |
| [BY](solvers/BY/reader.py) | 72 | 144 | 23.327 | 22.451 | 20.656 | 19.850 |
| [CI](solvers/CI/reader.py) | 72 | 144 | 23.347 | 22.085 | 20.729 | 19.560 |
| [BU](solvers/BU/reader.py) | 72 | 144 | 23.501 | 22.011 | 20.940 | 19.427 |
| [BW](solvers/BW/reader.py) | 72 | 144 | 23.590 | 22.713 | 20.883 | 20.065 |
| [BD](solvers/BD/reader.py) | 72 | 144 | 23.865 | 22.613 | 21.237 | 20.053 |
| [BO](solvers/BO/reader.py) | 72 | 144 | 24.153 | 22.790 | 21.246 | 19.962 |
| [AA](solvers/AA/reader.py) | 72 | 144 | 24.182 | 23.075 | 21.412 | 20.241 |
| [R](solvers/R/reader.py) | 72 | 136 | 24.332 | 22.909 | 23.434 | 21.892 |
| [V](solvers/V/reader.py) | 72 | 144 | 24.644 | 23.565 | 21.885 | 20.785 |
| [CR](solvers/CR/reader.py) | 72 | 144 | 25.483 | 24.695 | 22.619 | 21.794 |
| [AY](solvers/AY/reader.py) | 72 | 144 | 25.567 | 24.384 | 22.403 | 21.284 |
| [BH](solvers/BH/reader.py) | 72 | 136 | 26.348 | 23.555 | 24.967 | 22.383 |
| [AE](solvers/AE/reader.py) | 72 | 144 | 26.758 | 23.866 | 23.745 | 21.086 |
| [AS](solvers/AS/reader.py) | 72 | 144 | 27.848 | 26.484 | 24.826 | 23.457 |

## Correctness and scope

All 97,200 timed calls matched the complete five arguments, including the ten weights and signed slope. The earlier screen covered 3,645 expressions, including 1,838 accepted by the reference. On a further 576 examples the selected reader translated 298 directly and declined 35 valid forms. The combined reader rejected 243 other inputs. The reference agreed on all of them. These are finite examples of the arithmetic grammar. The partial functions require prior parameter checks and a complete fallback. Use the public API for ordinary calculations.

## Reproduction

Use a trusted checkout with Python 3.10 or newer. To repeat timings, use a fresh output path and the matching interpreter for each pass.

```sh
python3 -IBS -bb screen.py
python3 -IBS -bb extra.py
python3 -IBS -bb audit.py verify
work=$(mktemp -d)
python3 -IBS -bb measure.py --turn 1 --dest "$work/read-1.jsonl"
python3 -IBS -bb measure.py --turn 2 --dest "$work/read-2.jsonl"
```
