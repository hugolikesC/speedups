# Comparing 24 exact calculations in Go

[Plan](PLAN.md) · [Build and check](README.md) · [Timings](measurements) · [Rebuild](audit.py)

Method [BO](solvers/solve_BO.go) led on the first 72 initial problems and met the transfer target. Its mean time across the 72 transfer jobs was 923.14 and 1,038.31 nanoseconds. The median candidate took 1.453× and 1.372× as long. This comparison begins with validated numbers in a running Go program and ends with an exact integer. Parsing, starting a process and printing the answer cost extra.

## All candidates

Each time column gives the mean of the job medians in nanoseconds. The first time column alone determined the selection. Each allocation column gives mean allocations per call in that set, measured separately after one warm-up. The measurement counts heap allocations without measuring their size.

| Method | Initial 1 | Initial 2 | Transfer 1 | Transfer 2 | Allocations initial | Allocations transfer |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| [BO](solvers/solve_BO.go) | 534.21 | 682.39 | 923.14 | 1,038.31 | 7.36 | 7.79 |
| [BH](solvers/solve_BH.go) | 549.86 | 714.74 | 990.21 | 1,058.53 | 9.36 | 10.36 |
| [CI](solvers/solve_CI.go) | 577.56 | 711.21 | 1,009.93 | 1,085.71 | 8.82 | 9.92 |
| [AY](solvers/solve_AY.go) | 637.69 | 805.01 | 1,018.58 | 1,126.12 | 9.11 | 9.15 |
| [BJ](solvers/solve_BJ.go) | 637.81 | 799.78 | 1,141.31 | 1,221.67 | 11.24 | 13.58 |
| [CR](solvers/solve_CR.go) | 663.90 | 784.78 | 1,115.85 | 1,178.42 | 10.83 | 12.12 |
| [R](solvers/solve_R.go) | 667.92 | 791.24 | 1,170.78 | 1,254.04 | 9.62 | 10.94 |
| [BW](solvers/solve_BW.go) | 698.61 | 838.64 | 1,177.68 | 1,276.01 | 12.94 | 14.44 |
| [AS](solvers/solve_AS.go) | 704.28 | 854.18 | 1,096.65 | 1,214.12 | 10.04 | 11.18 |
| [BY](solvers/solve_BY.go) | 711.92 | 854.19 | 1,268.61 | 1,365.22 | 10.25 | 11.17 |
| [AN](solvers/solve_AN.go) | 737.38 | 913.17 | 1,351.38 | 1,420.75 | 13.88 | 15.81 |
| [BP](solvers/solve_BP.go) | 802.67 | 977.00 | 1,351.33 | 1,427.64 | 9.96 | 10.93 |
| [V](solvers/solve_V.go) | 805.65 | 964.21 | 1,296.36 | 1,408.61 | 9.26 | 9.71 |
| [AM](solvers/solve_AM.go) | 871.62 | 1,065.44 | 1,582.22 | 1,648.22 | 11.62 | 12.97 |
| [D](solvers/solve_D.go) | 876.76 | 1,087.43 | 1,455.40 | 1,534.15 | 10.24 | 11.43 |
| [BQ](solvers/solve_BQ.go) | 887.21 | 1,040.04 | 1,470.57 | 1,520.29 | 10.53 | 11.38 |
| [G](solvers/solve_G.go) | 889.49 | 1,049.85 | 1,519.65 | 1,524.85 | 10.74 | 11.71 |
| [CO](solvers/solve_CO.go) | 891.25 | 1,075.92 | 1,437.62 | 1,541.68 | 14.43 | 15.92 |
| [BD](solvers/solve_BD.go) | 915.53 | 1,073.50 | 1,330.97 | 1,436.29 | 10.75 | 11.49 |
| [BU](solvers/solve_BU.go) | 924.78 | 1,110.58 | 1,541.14 | 1,633.71 | 13.58 | 14.04 |
| [AA](solvers/solve_AA.go) | 927.78 | 1,079.28 | 1,419.06 | 1,538.85 | 13.03 | 15.56 |
| [BT](solvers/solve_BT.go) | 937.58 | 1,116.39 | 1,535.81 | 1,570.06 | 13.28 | 15.28 |
| [AE](solvers/solve_AE.go) | 963.03 | 1,119.25 | 1,486.17 | 1,582.79 | 15.15 | 18.10 |
| [CJ](solvers/solve_CJ.go) | 992.42 | 1,156.26 | 1,482.71 | 1,607.65 | 16.62 | 19.61 |

## The selected method by length

The fastest candidate for a particular subset is shown for context. The fixed selection is used in every row. The rank counts methods with a strictly smaller total and adds one. Overhead is relative to the fastest method on that row.

| Pass | Inputs | Positions | Selected ns | Rank | Fastest | Fastest ns | Overhead |
| ---: | --- | ---: | ---: | ---: | --- | ---: | ---: |
| 1 | applications | All | 534.21 | 1 | BO | 534.21 | 0.00% |
| 1 | applications | 8 | 48.79 | 4 | AM | 45.29 | 7.73% |
| 1 | applications | 200,000 | 317.71 | 1 | BO | 317.71 | 0.00% |
| 1 | applications | 10¹⁵ | 1,236.12 | 11 | CI | 958.29 | 28.99% |
| 1 | transfer | All | 923.14 | 1 | BO | 923.14 | 0.00% |
| 1 | transfer | 8 | 47.12 | 2 | CR | 47.04 | 0.18% |
| 1 | transfer | 200,000 | 592.12 | 1 | BO | 592.12 | 0.00% |
| 1 | transfer | 10¹⁵ | 2,130.17 | 11 | CI | 1,677.25 | 27.00% |
| 2 | applications | All | 682.39 | 1 | BO | 682.39 | 0.00% |
| 2 | applications | 8 | 59.12 | 14 | CR | 52.21 | 13.25% |
| 2 | applications | 200,000 | 340.33 | 1 | BO | 340.33 | 0.00% |
| 2 | applications | 10¹⁵ | 1,647.71 | 9 | CI | 1,300.25 | 26.72% |
| 2 | transfer | All | 1,038.31 | 1 | BO | 1,038.31 | 0.00% |
| 2 | transfer | 8 | 59.12 | 10 | AM | 50.58 | 16.89% |
| 2 | transfer | 200,000 | 616.50 | 1 | BO | 616.50 | 0.00% |
| 2 | transfer | 10¹⁵ | 2,439.29 | 11 | CI | 1,970.50 | 23.79% |

Each of 76,032 timing observations returned the exact expected integer. The second pass reversed job and method order. Both ran on one Apple Silicon Mac with one Go scheduler processor. Application inputs were already known from the Python study. These rankings do not predict other workloads.

All three recordings used the same executable with SHA-256 `a24186f742ad33cc8404cd763723f3922ca6b8282d4f81d5dbb4b5c718fffb6e`.
