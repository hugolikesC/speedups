# Pricing a rounded quantity when both time and volume matter

[Plan and limits](PLAN.md) · [Methods](solvers) · [Independent check](reference.py) · [Measurements](measurements) · [Directed tests](probes)

[CO](solvers/CO/solver.py) had the lowest total of the 72 initial medians in pass one. Across 24 other applications at 200,000 positions, ordinary loops took 1,301.6× and 1,278.2× as long. At eight positions the selected method won 0 and 0 of 24 comparisons with a loop. At 200,000 positions it beat a specialist on 0 and 0 of 24 applications.

Every time here measures a single calculation on an already valid expression with a fresh set of intermediate values. Imports, input generation, validation and checking are outside the interval. No saved answer or prebuilt application plan was used. The first measurements use CPython 3.13.18 on one Apple Silicon Mac. The second use 3.15.3 on the same machine with the orders reversed.

## Applications and controls

The [initial applications](applications) and [transfer applications](transfer) each have a local loop implementing their charging rules directly. The second group uses decreasing lines and signed offsets. [Initial specialists](specialists) and [transfer specialists](experts) know their own application structures. They can call the same cubic arithmetic routine. No direct loop was timed for a quadrillion positions. We report observed times only.

Each time is the mean of 24 per-application medians in microseconds, across seven blocks. A ratio above one favors the selected method over the named control. Low and high show per-job ratios.

| Pass | Group | Length | Control | Control µs | Selected µs | Ratio | Wins / ties / losses | Low | High |
| ---: | --- | ---: | --- | ---: | ---: | ---: | --- | ---: | ---: |
| 1 | applications | 8 | loop | 2.391 | 7.583 | 0.315× | 0 / 0 / 24 | 0.194× | 0.734× |
| 1 | applications | 8 | specialist | 1.436 | 7.583 | 0.189× | 0 / 0 / 24 | 0.097× | 0.398× |
| 1 | applications | 200,000 | loop | 41,772.462 | 17.632 | 2,369.133× | 24 / 0 / 0 | 1,896.637× | 3,229.946× |
| 1 | applications | 200,000 | specialist | 4.047 | 17.632 | 0.230× | 0 / 0 / 24 | 0.142× | 0.399× |
| 1 | applications | 1,000,000,000,000,000 | specialist | 4.219 | 17.007 | 0.248× | 0 / 0 / 24 | 0.147× | 0.514× |
| 1 | transfer | 8 | loop | 2.076 | 8.417 | 0.247× | 0 / 0 / 24 | 0.179× | 0.580× |
| 1 | transfer | 8 | specialist | 1.766 | 8.417 | 0.210× | 0 / 0 / 24 | 0.099× | 0.497× |
| 1 | transfer | 200,000 | loop | 29,744.844 | 22.853 | 1,301.597× | 24 / 0 / 0 | 768.607× | 1,944.202× |
| 1 | transfer | 200,000 | specialist | 5.476 | 22.853 | 0.240× | 0 / 0 / 24 | 0.115× | 0.457× |
| 1 | transfer | 1,000,000,000,000,000 | specialist | 5.488 | 23.563 | 0.233× | 0 / 0 / 24 | 0.064× | 0.461× |
| 2 | applications | 8 | loop | 1.989 | 6.717 | 0.296× | 0 / 0 / 24 | 0.181× | 0.663× |
| 2 | applications | 8 | specialist | 1.214 | 6.717 | 0.181× | 0 / 0 / 24 | 0.090× | 0.392× |
| 2 | applications | 200,000 | loop | 38,247.983 | 15.186 | 2,518.669× | 24 / 0 / 0 | 1,457.702× | 3,359.233× |
| 2 | applications | 200,000 | specialist | 3.458 | 15.186 | 0.228× | 0 / 0 / 24 | 0.141× | 0.486× |
| 2 | applications | 1,000,000,000,000,000 | specialist | 4.007 | 15.795 | 0.254× | 0 / 0 / 24 | 0.158× | 0.566× |
| 2 | transfer | 8 | loop | 1.726 | 7.481 | 0.231× | 0 / 0 / 24 | 0.159× | 0.652× |
| 2 | transfer | 8 | specialist | 1.493 | 7.481 | 0.200× | 0 / 0 / 24 | 0.097× | 0.535× |
| 2 | transfer | 200,000 | loop | 25,892.276 | 20.257 | 1,278.189× | 24 / 0 / 0 | 632.835× | 1,915.630× |
| 2 | transfer | 200,000 | specialist | 4.887 | 20.257 | 0.241× | 0 / 0 / 24 | 0.101× | 0.494× |
| 2 | transfer | 1,000,000,000,000,000 | specialist | 5.068 | 21.743 | 0.233× | 0 / 0 / 24 | 0.056× | 0.468× |

## Selection order

The selection column sums all 72 development medians in microseconds. The remaining columns show mean microseconds for the 24 transfer jobs at each length in each pass.

| Method | Selection sum | 8 first | 200,000 first | 10¹⁵ first | 8 second | 200,000 second | 10¹⁵ second |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| [CO](solvers/CO/solver.py) | 1013.337 | 8.417 | 22.853 | 23.563 | 7.481 | 20.257 | 21.743 |
| [CI](solvers/CI/solver.py) | 1019.251 | 7.915 | 22.009 | 23.127 | 7.163 | 20.247 | 21.705 |
| [BW](solvers/BW/solver.py) | 1023.292 | 7.847 | 26.257 | 26.804 | 6.868 | 23.484 | 24.182 |
| [V](solvers/V/solver.py) | 1076.755 | 8.714 | 24.377 | 24.960 | 7.864 | 22.049 | 23.307 |
| [BY](solvers/BY/solver.py) | 1082.841 | 8.109 | 22.830 | 23.363 | 7.062 | 20.257 | 21.486 |
| [BT](solvers/BT/solver.py) | 1084.211 | 11.061 | 29.840 | 30.200 | 10.352 | 28.056 | 28.832 |
| [BU](solvers/BU/solver.py) | 1093.251 | 11.257 | 30.182 | 30.556 | 10.679 | 28.580 | 29.552 |
| [G](solvers/G/solver.py) | 1128.500 | 9.380 | 24.780 | 25.601 | 8.597 | 23.062 | 23.847 |
| [AY](solvers/AY/solver.py) | 1134.208 | 8.637 | 24.639 | 25.106 | 7.919 | 22.681 | 24.106 |
| [AS](solvers/AS/solver.py) | 1140.459 | 10.045 | 29.717 | 31.559 | 9.278 | 27.375 | 29.514 |
| [BQ](solvers/BQ/solver.py) | 1146.042 | 10.528 | 24.741 | 25.354 | 9.611 | 23.222 | 24.205 |
| [BO](solvers/BO/solver.py) | 1153.460 | 10.746 | 25.437 | 25.665 | 9.931 | 23.653 | 24.790 |
| [AE](solvers/AE/solver.py) | 1167.503 | 12.547 | 33.648 | 34.512 | 12.226 | 33.413 | 34.184 |
| [BD](solvers/BD/solver.py) | 1168.875 | 8.852 | 25.677 | 26.104 | 8.016 | 23.417 | 24.578 |
| [AN](solvers/AN/solver.py) | 1176.215 | 9.103 | 25.292 | 25.988 | 8.224 | 23.080 | 24.424 |
| [BP](solvers/BP/solver.py) | 1192.503 | 12.314 | 33.972 | 34.569 | 11.882 | 32.670 | 34.057 |
| [R](solvers/R/solver.py) | 1192.795 | 11.458 | 31.441 | 32.264 | 10.924 | 30.378 | 31.149 |
| [AA](solvers/AA/solver.py) | 1224.336 | 9.233 | 25.858 | 26.962 | 8.300 | 23.415 | 25.137 |
| [BJ](solvers/BJ/solver.py) | 1225.511 | 9.590 | 25.792 | 26.583 | 8.464 | 23.106 | 24.406 |
| [D](solvers/D/solver.py) | 1243.962 | 9.099 | 25.257 | 25.970 | 8.049 | 22.434 | 23.997 |
| [AM](solvers/AM/solver.py) | 1257.165 | 10.037 | 31.262 | 32.993 | 9.438 | 29.116 | 31.649 |
| [BH](solvers/BH/solver.py) | 1341.130 | 12.682 | 37.198 | 37.674 | 12.151 | 35.208 | 36.264 |
| [CJ](solvers/CJ/solver.py) | 1511.415 | 13.936 | 37.746 | 38.380 | 13.420 | 36.472 | 37.420 |
| [CR](solvers/CR/solver.py) | 1846.796 | 11.387 | 37.469 | 39.174 | 10.420 | 34.207 | 35.827 |

## Correctness and replay

Each of the 24 general methods passed all 3,072 checks. They cover 432 generated application examples, 144 [known results](cases), 2,304 randomized inputs, 48 boundary examples and 144 directed probes. The reference searches each monotone part of a quadratic, uses interpolation to recover the active polynomial, then uses a separate sum over horizontal strips. Small cases also have a direct evaluator. All 51,744 timed results matched the expected integers. These are finite checks of this bounded input language.

Run the following from this directory with the repository present. Verification loads stored times. Collect fresh trials in a separate directory.

```sh
python3 -IBS -bb control.py
python3 -IBS -bb audit.py verify
work=$(mktemp -d)
python3.13 -IBS -bb measure.py --turn 1 --dest "$work/one.jsonl"
python3.15 -IBS -bb measure.py --turn 2 --dest "$work/two.jsonl"
```
