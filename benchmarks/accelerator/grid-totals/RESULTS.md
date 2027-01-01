# Sum a clipped grid by following the edges

[Plan and derivation](PLAN.md) · [Methods](solvers) · [Reference calculations](control.py) · [Applications](applications) · [Additional applications](transfer) · [Measurements](measurements)

[BP](solvers/BP/solver.py) had the lowest sum of 72 first-pass medians on the initial applications. On 24 additional grids of 640 × 480, ordinary loops took 201.2× and 132.5× as long. Computing one column at a time took 14.75× and 11.24× as long. The general winner beat an application specialist on 0 and 0 of those 24 grids. On a 3 × 4 grid it beat an ordinary loop on 1 and 0 of the 24 applications.

Each timing covers one calculation on already valid input. CPython 3.13.18 ran first on an Apple Silicon Mac. CPython 3.15.3 ran second on the same machine with job and method orders reversed. No plan or answer was shared between inputs. Imports, generation, validation and answer checking are outside the clock.

## What each control does

The loops evaluate each application's conditions and charge directly. The column method uses finite sums of powers to replace the inner loop. The original method finds every pair of edge crossings before choosing active limits. The [initial specialists](specialists) and [additional specialists](experts) can use features of a single application. Both groups of specialists have access to cubic and fourth-degree arithmetic.

Every additional application has a mixed constraint whose slope in lowest terms has a denominator over one million. A particular constraint can be redundant. The biggest grids have 10¹⁵ columns and 10¹⁵ − 37 rows. At that size we timed only methods that avoid scanning rows or columns.

The original method took 15.54× and 15.23× as long as the winner on the 640 × 480 additional grids. The table gives the mean of 24 medians in microseconds, each based on seven blocks. Ratios above one favor the selected method. The low and high columns show individual ratios.

| Pass | Group | Grid | Control | Control µs | Selected µs | Ratio | Wins / ties / losses | Low | High |
| ---: | --- | ---: | --- | ---: | ---: | ---: | --- | ---: | ---: |
| 1 | applications | 3 × 4 | loop | 2.257 | 3.340 | 0.676× | 0 / 0 / 24 | 0.492× | 0.973× |
| 1 | applications | 3 × 4 | columns | 3.309 | 3.340 | 0.991× | 11 / 0 / 13 | 0.849× | 1.073× |
| 1 | applications | 3 × 4 | Original | 13.413 | 3.340 | 4.016× | 24 / 0 / 0 | 3.128× | 4.904× |
| 1 | applications | 3 × 4 | specialist | 2.851 | 3.340 | 0.853× | 8 / 0 / 16 | 0.235× | 1.682× |
| 1 | applications | 640 × 480 | loop | 12,906.931 | 26.924 | 479.390× | 24 / 0 / 0 | 130.998× | 1,274.261× |
| 1 | applications | 640 × 480 | columns | 534.929 | 26.924 | 19.868× | 24 / 0 / 0 | 11.738× | 33.843× |
| 1 | applications | 640 × 480 | Original | 149.641 | 26.924 | 5.558× | 24 / 0 / 0 | 3.330× | 8.927× |
| 1 | applications | 640 × 480 | specialist | 14.675 | 26.924 | 0.545× | 0 / 0 / 24 | 0.118× | 0.824× |
| 1 | applications | large | Original | 253.882 | 44.856 | 5.660× | 24 / 0 / 0 | 3.446× | 10.157× |
| 1 | applications | large | specialist | 29.870 | 44.856 | 0.666× | 1 / 0 / 23 | 0.092× | 1.006× |
| 1 | transfer | 3 × 4 | loop | 3.391 | 5.635 | 0.602× | 1 / 0 / 23 | 0.443× | 1.253× |
| 1 | transfer | 3 × 4 | columns | 5.320 | 5.635 | 0.944× | 3 / 0 / 21 | 0.807× | 1.045× |
| 1 | transfer | 3 × 4 | Original | 30.599 | 5.635 | 5.430× | 24 / 0 / 0 | 3.963× | 8.179× |
| 1 | transfer | 3 × 4 | specialist | 3.469 | 5.635 | 0.616× | 4 / 0 / 20 | 0.162× | 2.112× |
| 1 | transfer | 640 × 480 | loop | 13,841.295 | 68.799 | 201.186× | 24 / 0 / 0 | 58.500× | 967.840× |
| 1 | transfer | 640 × 480 | columns | 1,014.752 | 68.799 | 14.750× | 24 / 0 / 0 | 10.289× | 22.092× |
| 1 | transfer | 640 × 480 | Original | 1,069.363 | 68.799 | 15.543× | 24 / 0 / 0 | 6.882× | 30.300× |
| 1 | transfer | 640 × 480 | specialist | 30.413 | 68.799 | 0.442× | 0 / 0 / 24 | 0.134× | 0.833× |
| 1 | transfer | large | Original | 3,600.495 | 210.125 | 17.135× | 24 / 0 / 0 | 5.568× | 27.179× |
| 1 | transfer | large | specialist | 96.387 | 210.125 | 0.459× | 0 / 0 / 24 | 0.132× | 0.902× |
| 2 | applications | 3 × 4 | loop | 1.786 | 2.780 | 0.643× | 0 / 0 / 24 | 0.508× | 0.894× |
| 2 | applications | 3 × 4 | columns | 2.752 | 2.780 | 0.990× | 10 / 2 / 12 | 0.791× | 1.121× |
| 2 | applications | 3 × 4 | Original | 11.705 | 2.780 | 4.211× | 24 / 0 / 0 | 3.275× | 5.688× |
| 2 | applications | 3 × 4 | specialist | 2.441 | 2.780 | 0.878× | 9 / 1 / 14 | 0.258× | 1.671× |
| 2 | applications | 640 × 480 | loop | 7,865.214 | 24.094 | 326.441× | 24 / 0 / 0 | 112.095× | 928.345× |
| 2 | applications | 640 × 480 | columns | 361.047 | 24.094 | 14.985× | 24 / 0 / 0 | 10.041× | 26.848× |
| 2 | applications | 640 × 480 | Original | 137.052 | 24.094 | 5.688× | 24 / 0 / 0 | 3.125× | 8.060× |
| 2 | applications | 640 × 480 | specialist | 12.208 | 24.094 | 0.507× | 0 / 0 / 24 | 0.081× | 0.898× |
| 2 | applications | large | Original | 270.028 | 46.227 | 5.841× | 24 / 0 / 0 | 3.535× | 10.850× |
| 2 | applications | large | specialist | 29.693 | 46.227 | 0.642× | 0 / 0 / 24 | 0.082× | 0.973× |
| 2 | transfer | 3 × 4 | loop | 2.818 | 4.719 | 0.597× | 0 / 0 / 24 | 0.403× | 0.991× |
| 2 | transfer | 3 × 4 | columns | 4.259 | 4.719 | 0.903× | 0 / 1 / 23 | 0.820× | 1.000× |
| 2 | transfer | 3 × 4 | Original | 28.015 | 4.719 | 5.937× | 24 / 0 / 0 | 4.213× | 8.054× |
| 2 | transfer | 3 × 4 | specialist | 2.990 | 4.719 | 0.634× | 4 / 0 / 20 | 0.192× | 2.363× |
| 2 | transfer | 640 × 480 | loop | 8,280.562 | 62.504 | 132.481× | 24 / 0 / 0 | 30.937× | 547.607× |
| 2 | transfer | 640 × 480 | columns | 702.632 | 62.504 | 11.241× | 24 / 0 / 0 | 7.900× | 17.361× |
| 2 | transfer | 640 × 480 | Original | 952.078 | 62.504 | 15.232× | 24 / 0 / 0 | 7.466× | 20.802× |
| 2 | transfer | 640 × 480 | specialist | 25.767 | 62.504 | 0.412× | 0 / 0 / 24 | 0.139× | 0.914× |
| 2 | transfer | large | Original | 4,061.639 | 234.769 | 17.301× | 24 / 0 / 0 | 6.000× | 27.763× |
| 2 | transfer | large | specialist | 105.062 | 234.769 | 0.448× | 0 / 0 / 24 | 0.123× | 0.928× |

## Selection order

The selection column sums all 72 development medians in microseconds. The remaining columns show mean microseconds for the 24 transfer jobs at each grid size in each pass.

| Method | Selection sum | 3 × 4 first | 640 × 480 first | Large first | 3 × 4 second | 640 × 480 second | Large second |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| [BP](solvers/BP/solver.py) | 1802.877 | 5.635 | 68.799 | 210.125 | 4.719 | 62.504 | 234.769 |
| [AN](solvers/AN/solver.py) | 1870.668 | 13.259 | 70.227 | 208.665 | 12.337 | 62.078 | 232.127 |
| [R](solvers/R/solver.py) | 1915.497 | 13.194 | 73.639 | 210.337 | 12.080 | 64.173 | 240.662 |
| [BU](solvers/BU/solver.py) | 1915.505 | 5.377 | 84.182 | 223.840 | 4.521 | 73.236 | 246.701 |
| [AS](solvers/AS/solver.py) | 1934.499 | 15.453 | 69.418 | 207.340 | 14.340 | 62.259 | 237.017 |
| [AM](solvers/AM/solver.py) | 1940.457 | 14.144 | 72.524 | 211.998 | 13.111 | 63.233 | 238.870 |
| [BH](solvers/BH/solver.py) | 1949.627 | 13.510 | 72.068 | 206.191 | 12.418 | 61.979 | 236.779 |
| [CJ](solvers/CJ/solver.py) | 1953.667 | 14.029 | 69.559 | 206.062 | 12.993 | 61.538 | 231.967 |
| [CI](solvers/CI/solver.py) | 1964.043 | 13.745 | 68.209 | 211.484 | 12.566 | 58.859 | 235.828 |
| [AA](solvers/AA/solver.py) | 1966.752 | 11.835 | 68.304 | 205.755 | 10.844 | 60.385 | 232.651 |
| [BT](solvers/BT/solver.py) | 1977.750 | 12.344 | 71.670 | 206.120 | 11.231 | 59.668 | 232.267 |
| [AY](solvers/AY/solver.py) | 1992.379 | 11.620 | 71.057 | 215.422 | 10.613 | 60.184 | 232.137 |
| [G](solvers/G/solver.py) | 1998.626 | 12.800 | 71.953 | 209.706 | 12.146 | 62.920 | 238.113 |
| [BY](solvers/BY/solver.py) | 2004.713 | 15.057 | 70.889 | 206.712 | 13.943 | 63.871 | 235.354 |
| [BQ](solvers/BQ/solver.py) | 2048.415 | 14.736 | 76.873 | 216.005 | 13.988 | 65.453 | 239.271 |
| [BO](solvers/BO/solver.py) | 2067.712 | 13.141 | 70.724 | 211.111 | 12.330 | 63.153 | 239.136 |
| [BJ](solvers/BJ/solver.py) | 2104.710 | 17.035 | 94.240 | 235.587 | 15.674 | 78.797 | 257.023 |
| [CR](solvers/CR/solver.py) | 2112.671 | 15.894 | 80.281 | 208.786 | 14.299 | 66.201 | 236.630 |
| [AE](solvers/AE/solver.py) | 2118.875 | 14.290 | 76.592 | 211.606 | 12.384 | 64.813 | 238.941 |
| [BW](solvers/BW/solver.py) | 2149.835 | 16.632 | 76.576 | 216.856 | 14.736 | 64.481 | 239.523 |
| [D](solvers/D/solver.py) | 2155.876 | 12.790 | 94.762 | 237.239 | 11.502 | 86.533 | 264.601 |
| [V](solvers/V/solver.py) | 2188.534 | 14.887 | 92.641 | 233.765 | 13.790 | 81.713 | 264.123 |
| [CO](solvers/CO/solver.py) | 2222.877 | 14.571 | 78.738 | 220.148 | 12.814 | 67.332 | 245.365 |
| [BD](solvers/BD/solver.py) | 2436.958 | 17.568 | 89.429 | 227.250 | 14.820 | 74.118 | 249.896 |
| [Original](control.py) | 10006.459 | 30.599 | 1069.363 | 3600.495 | 28.015 | 952.078 | 4061.639 |

## Correctness and replay

The 24 alternatives and the original method were checked on 2,452 grid totals. The checks included 576 application examples, 1,600 generated small grids, 180 larger grids and 96 [closed-form tests](cases). All 55,104 timed calculations matched the expected integer. For large grids, we independently interpolated the edge sums and also checked the transposed grid with x and y exchanged. These are finite tests of a bounded family.

Run the following from this directory with the repository present. Verification loads stored times. Collect fresh trials in a separate directory.

```sh
python3 -IBS -bb model.py
python3 -IBS -bb validate.py
python3 -IBS -bb audit.py verify
work=$(mktemp -d)
python3.13 -IBS -bb measure.py --turn 1 --dest "$work/one.jsonl"
python3.15 -IBS -bb measure.py --turn 2 --dest "$work/two.jsonl"
```
