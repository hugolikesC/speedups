# Reading three fields from a mixed request

[Plan](PLAN.md) · [Implementation](solvers) · [Recordings](measurements) · [Verification](audit.py)

Method [CO](solvers/split_CO.go) led on the development pass and met the adoption rule. On the compact transfer inputs the standard reader took 3.095× and 3.105× as long. On escaped commands, which take the general path, those ratios were 0.998× and 0.989×.

Each job is 32 prepared lines in memory. The complete reader checks all outer fields and validates the JSON data. It does not solve the request. The clock excludes input generation, file I/O, starting the process, arithmetic and output. Times are the mean of 24 job medians in microseconds. A ratio above one favors the selected method. The two passes ran on one Apple Silicon Mac with one Go scheduler processor. Pass two reversed job and method order.

| Pass | Cases | Standard µs | Selected µs | Ratio | Wins | Ties | Losses |
| ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | initial | 42.432 | 13.325 | 3.185× | 24 | 0 | 0 |
| 1 | transfer | 42.339 | 13.679 | 3.095× | 24 | 0 | 0 |
| 1 | escaped | 42.394 | 42.493 | 0.998× | 11 | 0 | 13 |
| 2 | initial | 41.568 | 13.220 | 3.144× | 24 | 0 | 0 |
| 2 | transfer | 42.165 | 13.580 | 3.105× | 24 | 0 | 0 |
| 2 | escaped | 42.099 | 42.566 | 0.989× | 11 | 0 | 13 |

## All ratios to the standard reader

| Method | Initial 1 | Initial 2 | Transfer 1 | Transfer 2 | Escaped 1 | Escaped 2 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| [CO](solvers/split_CO.go) | 3.185× | 3.144× | 3.095× | 3.105× | 0.998× | 0.989× |
| [R](solvers/split_R.go) | 3.164× | 3.122× | 3.081× | 3.069× | 1.007× | 0.996× |
| [BQ](solvers/split_BQ.go) | 3.137× | 3.030× | 3.078× | 3.048× | 0.999× | 1.001× |
| [G](solvers/split_G.go) | 3.113× | 3.155× | 3.090× | 3.102× | 1.003× | 0.991× |
| [AY](solvers/split_AY.go) | 3.079× | 3.106× | 3.050× | 3.044× | 0.988× | 1.004× |
| [BY](solvers/split_BY.go) | 3.036× | 2.983× | 2.952× | 2.944× | 1.000× | 0.987× |
| [BW](solvers/split_BW.go) | 3.034× | 2.999× | 2.973× | 2.984× | 1.009× | 0.994× |
| [AN](solvers/split_AN.go) | 3.031× | 3.069× | 3.008× | 3.000× | 1.006× | 0.996× |
| [BU](solvers/split_BU.go) | 3.013× | 2.985× | 2.969× | 2.963× | 1.003× | 0.999× |
| [AM](solvers/split_AM.go) | 3.007× | 3.005× | 2.955× | 2.956× | 1.008× | 0.990× |
| [CJ](solvers/split_CJ.go) | 3.005× | 2.985× | 2.959× | 2.944× | 1.000× | 0.999× |
| [CR](solvers/split_CR.go) | 3.004× | 2.973× | 2.944× | 2.956× | 1.010× | 1.003× |
| [V](solvers/split_V.go) | 3.004× | 3.026× | 2.967× | 2.956× | 1.002× | 0.991× |
| [CI](solvers/split_CI.go) | 2.995× | 3.009× | 2.963× | 2.972× | 1.000× | 1.002× |
| [AA](solvers/split_AA.go) | 2.991× | 2.990× | 2.968× | 2.968× | 0.995× | 1.004× |
| [AS](solvers/split_AS.go) | 2.988× | 2.979× | 2.959× | 2.940× | 1.003× | 1.006× |
| [D](solvers/split_D.go) | 2.985× | 3.023× | 2.968× | 2.958× | 1.002× | 1.003× |
| [BT](solvers/split_BT.go) | 2.984× | 2.894× | 2.933× | 2.934× | 0.998× | 0.985× |
| [BJ](solvers/split_BJ.go) | 2.974× | 3.013× | 2.969× | 2.963× | 1.008× | 1.002× |
| [BD](solvers/split_BD.go) | 2.967× | 2.933× | 2.941× | 2.929× | 0.984× | 0.997× |
| [BP](solvers/split_BP.go) | 2.965× | 2.964× | 2.951× | 2.933× | 1.001× | 0.999× |
| [AE](solvers/split_AE.go) | 2.960× | 2.952× | 2.924× | 2.947× | 1.013× | 1.001× |
| [BH](solvers/split_BH.go) | 2.952× | 2.944× | 2.919× | 2.905× | 0.992× | 1.001× |
| [BO](solvers/split_BO.go) | 2.931× | 2.948× | 2.890× | 2.918× | 1.004× | 1.007× |

All 24 partial readers agreed on 10,176 input lines before measurement. The controller checked every field of 1,036,800 decoded requests in 32,400 timed packets. The transfer inputs use new parameter values in the same applications as development.

## Reproduction

Use a trusted checkout with Python 3.10 or later and a local Go toolchain. The published passes used Go 1.27.5. Python 3.13 and 3.15 controlled passes one and two respectively.

```sh
work=$(mktemp -d)
python3 -IBS -bb trials.py build "$work/bench"
python3 -IBS -bb trials.py check "$work/bench"
python3 -IBS -bb audit.py verify
python3 -IBS -bb trials.py record "$work/bench" --turn 1 --dest "$work/fresh-1.jsonl"
python3 -IBS -bb trials.py record "$work/bench" --turn 2 --dest "$work/fresh-2.jsonl"
```

Test binary SHA-256 `ccfb9e2aeb894784bfdfd72b1e97477db4a0934197ec24f001f6fd9cd2ac3c2c`.
