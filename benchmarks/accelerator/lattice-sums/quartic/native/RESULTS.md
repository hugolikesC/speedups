# Native fourth-degree totals for schedule and grid boundaries

[Plan](PLAN.md) · [Methods](solvers) · [Input generators](corpus.py) · [Verification and timing](measure.py) · [Recorded blocks](measurements)

[CJ](solvers/fourth_CJ.go) had the lowest total of the 96 initial medians in pass one. On 96 additional inputs it averaged 19.298 and 15.642 µs per calculation. The runner-up on the initial inputs, [BW](solvers/fourth_BW.go), took 1.023× and 1.026× as long on the additional inputs.

The inputs are already typed. The clock covers computing the exact polynomial sum, including any setup by the method. It excludes launching a command, reading JSON and comparing the output. There is no stored answer, saved plan or persistent worker process available to the caller.

## Comparison by shape

Each row averages 16 additional per-input medians over seven shuffled blocks. The second pass reverses the problem and method orders. Ratios above one favor the selected routine. Wins refer to individual medians for that routine against the first runner-up.

| Pass | Shape | Selected µs | Runner-up µs | Ratio | Wins / ties / losses |
| ---: | --- | ---: | ---: | ---: | --- |
| 1 | small divisors | 8.664 | 9.164 | 1.058× | 13 / 0 / 3 |
| 1 | dense | 27.393 | 28.273 | 1.032× | 12 / 1 / 3 |
| 1 | one term | 16.365 | 16.927 | 1.034× | 11 / 0 / 5 |
| 1 | long chain | 44.107 | 45.550 | 1.033× | 9 / 0 / 7 |
| 1 | flat | 2.846 | 2.914 | 1.024× | 6 / 2 / 8 |
| 1 | primitive | 16.414 | 15.659 | 0.954× | 4 / 1 / 11 |
| 2 | small divisors | 7.755 | 8.112 | 1.046× | 8 / 1 / 7 |
| 2 | dense | 24.667 | 25.617 | 1.039× | 11 / 0 / 5 |
| 2 | one term | 13.958 | 14.622 | 1.048× | 11 / 0 / 5 |
| 2 | long chain | 31.133 | 31.594 | 1.015× | 7 / 1 / 8 |
| 2 | flat | 2.070 | 2.044 | 0.987× | 9 / 0 / 7 |
| 2 | primitive | 14.266 | 14.289 | 1.002× | 7 / 0 / 9 |

## Full ordering

Each cell is a mean of 96 per-problem medians, in microseconds. Only the first time column determined the order.

| Method | Initial first | Initial second | Other first | Other second |
| --- | ---: | ---: | ---: | ---: |
| [CJ](solvers/fourth_CJ.go) | 17.986 | 16.727 | 19.298 | 15.642 |
| [BW](solvers/fourth_BW.go) | 18.723 | 16.595 | 19.748 | 16.046 |
| [BH](solvers/fourth_BH.go) | 19.197 | 17.257 | 20.171 | 16.580 |
| [BD](solvers/fourth_BD.go) | 19.555 | 17.520 | 20.564 | 16.835 |
| [BO](solvers/fourth_BO.go) | 19.681 | 17.455 | 20.721 | 16.797 |
| [BT](solvers/fourth_BT.go) | 19.865 | 17.577 | 20.911 | 17.314 |
| [AY](solvers/fourth_AY.go) | 19.926 | 18.446 | 20.860 | 17.077 |
| [AN](solvers/fourth_AN.go) | 20.041 | 18.221 | 21.667 | 17.557 |
| [BJ](solvers/fourth_BJ.go) | 20.122 | 18.321 | 21.539 | 17.424 |
| [G](solvers/fourth_G.go) | 20.132 | 18.056 | 21.382 | 17.194 |
| [R](solvers/fourth_R.go) | 20.473 | 18.545 | 21.173 | 17.427 |
| [AM](solvers/fourth_AM.go) | 20.835 | 18.930 | 22.218 | 18.307 |
| [V](solvers/fourth_V.go) | 20.859 | 18.450 | 21.712 | 17.536 |
| [BQ](solvers/fourth_BQ.go) | 20.962 | 18.440 | 21.974 | 17.767 |
| [D](solvers/fourth_D.go) | 21.008 | 18.393 | 22.316 | 17.918 |
| [BP](solvers/fourth_BP.go) | 21.196 | 18.639 | 22.472 | 18.555 |
| [CI](solvers/fourth_CI.go) | 21.313 | 18.871 | 22.105 | 18.220 |
| [CO](solvers/fourth_CO.go) | 22.031 | 20.377 | 23.637 | 18.730 |
| [BU](solvers/fourth_BU.go) | 22.231 | 20.581 | 24.048 | 19.606 |
| [AE](solvers/fourth_AE.go) | 22.424 | 20.260 | 24.159 | 19.595 |
| [AS](solvers/fourth_AS.go) | 22.825 | 20.593 | 24.408 | 19.947 |
| [CR](solvers/fourth_CR.go) | 23.792 | 21.421 | 25.083 | 20.497 |
| [AA](solvers/fourth_AA.go) | 24.971 | 22.570 | 26.650 | 21.668 |
| [BY](solvers/fourth_BY.go) | 26.248 | 24.623 | 28.495 | 22.864 |

## Evidence and replay

The checks covered 779 signed examples and all 192 timing inputs for each candidate. They used short direct sums, residue progressions and an independent interpolation calculation. They also examined inputs after the call and the earlier result after a later calculation with shared zero coefficients.

Of 24 methods, 24 passed. The two timing passes checked 64,512 answers on one Apple Silicon Mac, with the Go scheduler limited to one logical processor. Close results can change order across runs or machines.


Build from this directory using local Go and Python installations. The audit replays stored times without a Go toolchain. Use separate paths for new measurements.

~~~sh
python3 -IBS -bb audit.py verify
work=$(mktemp -d)
CGO_ENABLED=0 go build -buildvcs=false -trimpath -o "$work/fourth" solvers/*.go
python3 -IBS -bb measure.py "$work/fourth"
python3 -IBS -bb measure.py "$work/fourth" --turn 1 --dest "$work/first.jsonl"
python3 -IBS -bb measure.py "$work/fourth" --turn 2 --dest "$work/second.jsonl"
~~~
