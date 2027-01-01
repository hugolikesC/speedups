# Two operations sharing one boundary calculation

[Protocol](PLAN.md) · [Build](build.py) · [Check and measure](records.py) · [Recorded calls](measurements) · [Selected fourth-degree method](../../lattice-sums/quartic/native/RESULTS.md)

Each method could use the same fourth-degree operation, CJ. The selected routine for each problem had the lowest sum of medians on 72 initial inputs. Each row below uses 24 different applications at a fixed size. The fastest and slowest times are the extremes across the eligible methods at that size. The comparison against the next initial method counts individual medians. Ratios above one favor the selected routine.

The timing includes each calculation on a new typed request. Every answer was checked outside the timer. The clock excludes JSON input, process launch and printing. Measurements ran on one Apple Silicon Mac with Go limited to one logical processor. Seven shuffled blocks per input were run again in reverse order. Small leads may change on another run.

## Clipped grid

The selected method was [BY](../../grid-totals/native/solvers/grid_BY.go). Over 72 further inputs it averaged 105.284 and 102.245 µs. The next initial method, [V](../../grid-totals/native/solvers/grid_V.go), took 0.983× and 1.052× as long. 24 of 24 candidates passed 2,596 checks each. The two timing passes checked 48,384 answers.

| Grid width | Pass | Selected µs | Next µs | Next / selected | Wins / ties / losses | Best µs | Slowest µs |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 3 | 1 | 0.740 | 0.627 | 0.847× | 2 / 1 / 21 | 0.573 | 20.021 |
| 3 | 2 | 0.708 | 0.615 | 0.868× | 2 / 3 / 19 | 0.547 | 18.095 |
| 640 | 1 | 88.767 | 78.750 | 0.887× | 7 / 0 / 17 | 74.337 | 100.639 |
| 640 | 2 | 78.391 | 83.495 | 1.065× | 9 / 0 / 15 | 77.257 | 108.090 |
| 1,000,000,000,000,000 | 1 | 226.344 | 231.162 | 1.021× | 15 / 0 / 9 | 210.967 | 297.661 |
| 1,000,000,000,000,000 | 2 | 227.637 | 238.628 | 1.048× | 14 / 0 / 10 | 218.516 | 273.976 |

The columns below give the mean of 72 per-input medians in microseconds. Only the initial first pass determines the ordering.

| Method | Initial first | Initial second | Other first | Other second |
| --- | ---: | ---: | ---: | ---: |
| [BY](../../grid-totals/native/solvers/grid_BY.go) | 22.460 | 27.639 | 105.284 | 102.245 |
| [V](../../grid-totals/native/solvers/grid_V.go) | 23.205 | 23.447 | 103.513 | 107.579 |
| [AE](../../grid-totals/native/solvers/grid_AE.go) | 25.315 | 23.862 | 97.306 | 105.713 |
| [AY](../../grid-totals/native/solvers/grid_AY.go) | 25.922 | 27.514 | 106.341 | 108.789 |
| [AM](../../grid-totals/native/solvers/grid_AM.go) | 26.001 | 25.745 | 114.426 | 117.825 |
| [CR](../../grid-totals/native/solvers/grid_CR.go) | 26.361 | 26.172 | 98.527 | 104.280 |
| [BT](../../grid-totals/native/solvers/grid_BT.go) | 26.917 | 26.605 | 112.726 | 110.332 |
| [BP](../../grid-totals/native/solvers/grid_BP.go) | 27.683 | 29.233 | 110.021 | 109.988 |
| [BQ](../../grid-totals/native/solvers/grid_BQ.go) | 28.031 | 26.890 | 102.100 | 114.290 |
| [BD](../../grid-totals/native/solvers/grid_BD.go) | 28.046 | 30.048 | 117.665 | 121.922 |
| [CI](../../grid-totals/native/solvers/grid_CI.go) | 28.110 | 24.531 | 102.452 | 106.679 |
| [AN](../../grid-totals/native/solvers/grid_AN.go) | 28.221 | 28.647 | 110.469 | 109.635 |
| [BJ](../../grid-totals/native/solvers/grid_BJ.go) | 28.803 | 26.023 | 119.431 | 116.844 |
| [D](../../grid-totals/native/solvers/grid_D.go) | 28.933 | 27.073 | 117.945 | 119.985 |
| [AS](../../grid-totals/native/solvers/grid_AS.go) | 29.174 | 43.645 | 111.767 | 107.712 |
| [CJ](../../grid-totals/native/solvers/grid_CJ.go) | 29.498 | 32.412 | 108.115 | 112.885 |
| [CO](../../grid-totals/native/solvers/grid_CO.go) | 29.504 | 27.194 | 117.890 | 114.927 |
| [BO](../../grid-totals/native/solvers/grid_BO.go) | 30.395 | 29.679 | 119.538 | 125.372 |
| [BH](../../grid-totals/native/solvers/grid_BH.go) | 30.397 | 27.312 | 114.639 | 113.785 |
| [BU](../../grid-totals/native/solvers/grid_BU.go) | 30.716 | 27.890 | 109.679 | 106.726 |
| [R](../../grid-totals/native/solvers/grid_R.go) | 31.171 | 29.416 | 105.536 | 110.444 |
| [G](../../grid-totals/native/solvers/grid_G.go) | 33.562 | 32.089 | 137.984 | 118.635 |
| [AA](../../grid-totals/native/solvers/grid_AA.go) | 34.522 | 31.994 | 108.834 | 117.186 |
| [BW](../../grid-totals/native/solvers/grid_BW.go) | 34.669 | 46.278 | 114.352 | 120.917 |

## Two rounded schedules

The selected method was [BT](../../lattice-sums/native/solvers/paired_BT.go). Over 72 further inputs it averaged 15.829 and 14.791 µs. The next initial method, [BQ](../../lattice-sums/native/solvers/paired_BQ.go), took 0.999× and 0.995× as long. 24 of 24 candidates passed 14,292 checks each. The two timing passes checked 48,384 answers.

| Terms | Pass | Selected µs | Next µs | Next / selected | Wins / ties / losses | Best µs | Slowest µs |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 8 | 1 | 0.141 | 0.174 | 1.235× | 19 / 5 / 0 | 0.134 | 4.257 |
| 8 | 2 | 0.134 | 0.172 | 1.286× | 19 / 3 / 2 | 0.132 | 4.580 |
| 200,000 | 1 | 20.339 | 20.825 | 1.024× | 16 / 0 / 8 | 19.403 | 21.781 |
| 200,000 | 2 | 18.432 | 17.814 | 0.966× | 14 / 0 / 10 | 17.285 | 20.564 |
| 1,000,000,000,000,000 | 1 | 27.007 | 26.450 | 0.979× | 14 / 0 / 10 | 25.111 | 27.639 |
| 1,000,000,000,000,000 | 2 | 25.806 | 26.179 | 1.014× | 18 / 0 / 6 | 24.651 | 28.286 |

The columns below give the mean of 72 per-input medians in microseconds. Only the initial first pass determines the ordering.

| Method | Initial first | Initial second | Other first | Other second |
| --- | ---: | ---: | ---: | ---: |
| [BT](../../lattice-sums/native/solvers/paired_BT.go) | 5.446 | 5.264 | 15.829 | 14.791 |
| [BQ](../../lattice-sums/native/solvers/paired_BQ.go) | 5.479 | 4.839 | 15.816 | 14.722 |
| [BH](../../lattice-sums/native/solvers/paired_BH.go) | 5.567 | 5.130 | 15.520 | 14.786 |
| [AE](../../lattice-sums/native/solvers/paired_AE.go) | 5.609 | 5.080 | 15.345 | 15.084 |
| [AA](../../lattice-sums/native/solvers/paired_AA.go) | 5.627 | 5.144 | 15.119 | 14.844 |
| [BD](../../lattice-sums/native/solvers/paired_BD.go) | 5.795 | 5.259 | 15.843 | 15.198 |
| [CI](../../lattice-sums/native/solvers/paired_CI.go) | 6.009 | 5.500 | 15.835 | 14.851 |
| [R](../../lattice-sums/native/solvers/paired_R.go) | 6.105 | 5.666 | 16.786 | 16.940 |
| [AS](../../lattice-sums/native/solvers/paired_AS.go) | 6.504 | 6.238 | 16.888 | 16.232 |
| [BW](../../lattice-sums/native/solvers/paired_BW.go) | 6.609 | 6.330 | 17.160 | 16.797 |
| [D](../../lattice-sums/native/solvers/paired_D.go) | 6.688 | 6.288 | 16.520 | 15.657 |
| [CR](../../lattice-sums/native/solvers/paired_CR.go) | 6.734 | 6.334 | 16.859 | 17.466 |
| [G](../../lattice-sums/native/solvers/paired_G.go) | 6.745 | 6.352 | 16.622 | 16.147 |
| [AY](../../lattice-sums/native/solvers/paired_AY.go) | 6.778 | 6.331 | 17.104 | 16.605 |
| [BO](../../lattice-sums/native/solvers/paired_BO.go) | 6.815 | 6.447 | 16.502 | 16.189 |
| [CJ](../../lattice-sums/native/solvers/paired_CJ.go) | 6.834 | 6.390 | 16.983 | 16.417 |
| [BU](../../lattice-sums/native/solvers/paired_BU.go) | 6.876 | 6.545 | 16.444 | 15.601 |
| [BP](../../lattice-sums/native/solvers/paired_BP.go) | 6.877 | 6.541 | 16.975 | 16.693 |
| [BJ](../../lattice-sums/native/solvers/paired_BJ.go) | 6.898 | 6.201 | 16.660 | 16.767 |
| [AN](../../lattice-sums/native/solvers/paired_AN.go) | 6.935 | 6.479 | 17.170 | 16.303 |
| [V](../../lattice-sums/native/solvers/paired_V.go) | 6.955 | 6.576 | 16.660 | 16.546 |
| [BY](../../lattice-sums/native/solvers/paired_BY.go) | 6.970 | 6.553 | 16.821 | 15.697 |
| [CO](../../lattice-sums/native/solvers/paired_CO.go) | 7.029 | 6.824 | 17.749 | 16.673 |
| [AM](../../lattice-sums/native/solvers/paired_AM.go) | 7.159 | 6.574 | 17.664 | 16.365 |

## Reproduce the checks

The first line verifies the recorded data using Python alone. The rest builds both sets of Go methods in separate directories and writes new measurements outside the project.

~~~sh
python3 -IBS -bb audit.py verify
work=$(mktemp -d)
for op in grid paired
do
  python3 -IBS -bb build.py "$op" "$work/$op"
  python3 -IBS -bb records.py "$op" "$work/$op" --dest "$work/logs"
done
~~~
