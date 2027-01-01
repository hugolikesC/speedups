# Compare two rounded schedules without visiting each switch

[Comparison protocol](APPLICATIONS.md) · [Derivation](PLAN.md) · [Methods](solvers) · [Checks](control.py) · [Measurements](measurements) · [Directed tests](cases)

[R](solvers/R/solver.py) had the lowest total of the 72 initial medians in pass one. Across 24 other applications at 200,000 positions, ordinary loops took 1,200.1× and 1,225.5× as long. At eight positions the selected method won 0 and 0 of 24 comparisons with a loop. At 200,000 positions it beat a specialist on 4 and 2 of 24 applications.

Every time here measures a single calculation on an already valid expression with a fresh set of intermediate values. Imports, input generation, validation and checking are outside the interval. No saved answer or prebuilt application plan was used. The first measurements use CPython 3.13.18 on one Apple Silicon Mac. The second use 3.15.3 on the same machine with the orders reversed.

## Applications and controls

The [initial applications](applications) and [transfer applications](transfer) include the loop for each problem. All transfer examples use different rational rates and joint periods of the fractional parts exceeding one million steps. Each long input switched rules at least 31 times in the first 1,000 positions. The [initial specialists](specialists) can call the cubic helper. The [transfer specialists](experts) also have access to the fourth-degree helper. The original construction uses both helpers. No direct loop was timed for a quadrillion positions.

The selected method combines the baseline charge with one of the two sums in an uncertain interval. It shifts the coordinate to the start of the interval and sometimes avoids a fourth-degree sum entirely. Compared with this method, the [original construction](geometry.py) averaged 1.87× and 1.91× as long on the 200,000-position transfer examples.

Each time is the mean of 24 per-application medians in microseconds, across seven blocks. A ratio above one favors the selected method over the named control. Low and high show per-job ratios.

| Pass | Group | Length | Control | Control µs | Selected µs | Ratio | Wins / ties / losses | Low | High |
| ---: | --- | ---: | --- | ---: | ---: | ---: | --- | ---: | ---: |
| 1 | applications | 8 | loop | 1.425 | 4.681 | 0.305× | 0 / 0 / 24 | 0.178× | 0.570× |
| 1 | applications | 8 | Original | 7.700 | 4.681 | 1.645× | 24 / 0 / 0 | 1.202× | 2.169× |
| 1 | applications | 8 | specialist | 1.220 | 4.681 | 0.261× | 0 / 0 / 24 | 0.090× | 0.477× |
| 1 | applications | 200,000 | loop | 24,016.379 | 10.875 | 2,208.394× | 24 / 0 / 0 | 562.069× | 6,862.188× |
| 1 | applications | 200,000 | Original | 18.917 | 10.875 | 1.739× | 24 / 0 / 0 | 1.084× | 2.255× |
| 1 | applications | 200,000 | specialist | 5.040 | 10.875 | 0.463× | 1 / 0 / 23 | 0.061× | 1.126× |
| 1 | applications | 1,000,000,000,000,000 | Original | 19.182 | 11.380 | 1.686× | 24 / 0 / 0 | 1.034× | 2.657× |
| 1 | applications | 1,000,000,000,000,000 | specialist | 4.771 | 11.380 | 0.419× | 1 / 0 / 23 | 0.046× | 1.155× |
| 1 | transfer | 8 | loop | 1.641 | 5.340 | 0.307× | 0 / 0 / 24 | 0.191× | 0.722× |
| 1 | transfer | 8 | Original | 9.936 | 5.340 | 1.860× | 24 / 0 / 0 | 1.581× | 2.230× |
| 1 | transfer | 8 | specialist | 2.832 | 5.340 | 0.530× | 1 / 1 / 22 | 0.151× | 1.378× |
| 1 | transfer | 200,000 | loop | 35,235.705 | 29.361 | 1,200.080× | 24 / 0 / 0 | 387.166× | 2,941.400× |
| 1 | transfer | 200,000 | Original | 54.910 | 29.361 | 1.870× | 24 / 0 / 0 | 1.461× | 2.219× |
| 1 | transfer | 200,000 | specialist | 18.637 | 29.361 | 0.635× | 4 / 0 / 20 | 0.140× | 1.182× |
| 1 | transfer | 1,000,000,000,000,000 | Original | 70.278 | 42.814 | 1.641× | 24 / 0 / 0 | 1.038× | 2.111× |
| 1 | transfer | 1,000,000,000,000,000 | specialist | 29.945 | 42.814 | 0.699× | 2 / 0 / 22 | 0.096× | 1.004× |
| 2 | applications | 8 | loop | 1.280 | 4.677 | 0.274× | 0 / 0 / 24 | 0.157× | 0.600× |
| 2 | applications | 8 | Original | 7.950 | 4.677 | 1.700× | 24 / 0 / 0 | 1.184× | 2.148× |
| 2 | applications | 8 | specialist | 1.128 | 4.677 | 0.241× | 0 / 0 / 24 | 0.097× | 0.390× |
| 2 | applications | 200,000 | loop | 21,222.297 | 10.493 | 2,022.479× | 24 / 0 / 0 | 379.486× | 7,261.775× |
| 2 | applications | 200,000 | Original | 19.438 | 10.493 | 1.852× | 24 / 0 / 0 | 1.130× | 2.586× |
| 2 | applications | 200,000 | specialist | 4.884 | 10.493 | 0.465× | 1 / 0 / 23 | 0.047× | 1.232× |
| 2 | applications | 1,000,000,000,000,000 | Original | 21.090 | 12.153 | 1.735× | 24 / 0 / 0 | 1.061× | 2.807× |
| 2 | applications | 1,000,000,000,000,000 | specialist | 4.894 | 12.153 | 0.403× | 1 / 0 / 23 | 0.040× | 1.139× |
| 2 | transfer | 8 | loop | 1.549 | 5.358 | 0.289× | 0 / 0 / 24 | 0.158× | 0.632× |
| 2 | transfer | 8 | Original | 10.417 | 5.358 | 1.944× | 24 / 0 / 0 | 1.673× | 2.521× |
| 2 | transfer | 8 | specialist | 2.514 | 5.358 | 0.469× | 1 / 0 / 23 | 0.136× | 1.091× |
| 2 | transfer | 200,000 | loop | 38,791.821 | 31.654 | 1,225.477× | 24 / 0 / 0 | 381.307× | 3,199.725× |
| 2 | transfer | 200,000 | Original | 60.613 | 31.654 | 1.915× | 24 / 0 / 0 | 1.505× | 2.356× |
| 2 | transfer | 200,000 | specialist | 19.061 | 31.654 | 0.602× | 2 / 0 / 22 | 0.129× | 1.082× |
| 2 | transfer | 1,000,000,000,000,000 | Original | 81.163 | 51.174 | 1.586× | 24 / 0 / 0 | 1.084× | 2.240× |
| 2 | transfer | 1,000,000,000,000,000 | specialist | 31.455 | 51.174 | 0.615× | 1 / 0 / 23 | 0.091× | 1.032× |

## Selection order

The selection column sums all 72 development medians in microseconds. The remaining columns show mean microseconds for the 24 transfer jobs at each length in each pass.

| Method | Selection sum | 8 first | 200,000 first | 10¹⁵ first | 8 second | 200,000 second | 10¹⁵ second |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| [R](solvers/R/solver.py) | 646.457 | 5.340 | 29.361 | 42.814 | 5.358 | 31.654 | 51.174 |
| [D](solvers/D/solver.py) | 674.504 | 5.898 | 29.769 | 43.896 | 5.906 | 32.778 | 50.299 |
| [BO](solvers/BO/solver.py) | 675.003 | 5.816 | 31.321 | 45.104 | 5.592 | 33.024 | 50.479 |
| [BH](solvers/BH/solver.py) | 677.118 | 5.205 | 30.870 | 44.054 | 5.073 | 33.071 | 50.767 |
| [AA](solvers/AA/solver.py) | 689.373 | 4.719 | 30.946 | 43.064 | 4.736 | 33.811 | 48.799 |
| [CJ](solvers/CJ/solver.py) | 690.913 | 5.368 | 28.872 | 42.773 | 5.191 | 30.823 | 48.828 |
| [AN](solvers/AN/solver.py) | 691.004 | 5.950 | 32.509 | 45.642 | 5.764 | 36.163 | 52.559 |
| [G](solvers/G/solver.py) | 706.749 | 2.974 | 33.156 | 47.234 | 2.727 | 36.727 | 53.608 |
| [AS](solvers/AS/solver.py) | 715.416 | 6.040 | 30.135 | 43.542 | 5.984 | 32.778 | 49.713 |
| [BQ](solvers/BQ/solver.py) | 718.623 | 6.012 | 31.377 | 45.953 | 5.837 | 33.675 | 50.266 |
| [AM](solvers/AM/solver.py) | 730.957 | 5.191 | 29.700 | 43.875 | 5.153 | 32.677 | 50.207 |
| [BU](solvers/BU/solver.py) | 735.292 | 3.502 | 31.764 | 42.728 | 3.139 | 33.698 | 48.691 |
| [BJ](solvers/BJ/solver.py) | 737.584 | 4.247 | 29.911 | 42.830 | 4.003 | 32.870 | 47.524 |
| [AE](solvers/AE/solver.py) | 750.251 | 5.620 | 30.729 | 43.736 | 5.441 | 32.906 | 50.398 |
| [BW](solvers/BW/solver.py) | 752.081 | 5.665 | 32.429 | 45.141 | 5.557 | 35.646 | 52.918 |
| [BD](solvers/BD/solver.py) | 755.460 | 5.748 | 32.102 | 45.229 | 5.639 | 34.866 | 51.326 |
| [AY](solvers/AY/solver.py) | 756.999 | 3.104 | 33.759 | 45.951 | 2.927 | 38.273 | 54.660 |
| [CR](solvers/CR/solver.py) | 770.542 | 5.984 | 31.222 | 44.710 | 5.764 | 33.892 | 50.361 |
| [BT](solvers/BT/solver.py) | 775.419 | 6.102 | 34.781 | 47.677 | 6.073 | 38.531 | 55.149 |
| [BY](solvers/BY/solver.py) | 782.628 | 5.587 | 29.705 | 43.577 | 5.483 | 31.931 | 49.385 |
| [CI](solvers/CI/solver.py) | 797.166 | 5.292 | 33.481 | 45.929 | 5.450 | 37.177 | 53.331 |
| [CO](solvers/CO/solver.py) | 821.459 | 6.153 | 30.917 | 40.906 | 6.123 | 33.205 | 47.078 |
| [BP](solvers/BP/solver.py) | 825.250 | 7.552 | 33.120 | 46.727 | 7.550 | 35.884 | 55.625 |
| [V](solvers/V/solver.py) | 965.080 | 7.521 | 37.234 | 47.507 | 7.811 | 41.986 | 54.436 |
| [Original](geometry.py) | 1099.164 | 9.936 | 54.910 | 70.278 | 10.417 | 60.613 | 81.163 |

## Correctness and replay

The original and all 24 alternatives passed 5,052 checks each, including 432 application examples, 600 signed comparisons and 4,020 independent controls. All 53,760 timed jobs returned the expected integers. A further 96 targeted examples matched every method. The selected calculation also passed 9,000 direct or periodic [phase checks](check_phase.py). These are finite checks of this bounded input language.

Run the following from this directory with the repository present. Verification loads stored times. Collect fresh trials in a separate directory.

```sh
python3 -IBS -bb model.py
python3 -IBS -bb probes.py
python3 -IBS -bb check_phase.py
python3 -IBS -bb audit.py verify
work=$(mktemp -d)
python3.13 -IBS -bb measure.py --turn 1 --dest "$work/one.jsonl"
python3.15 -IBS -bb measure.py --turn 2 --dest "$work/two.jsonl"
```
