# Exact arithmetic with and without the reader

[Selection rule](PLAN.md) · [Method](README.md) · [First pass](measurements/pass-1.jsonl) · [Reverse pass](measurements/pass-2.jsonl) · [Allocations](measurements/pass-0.jsonl)

[CR](solvers/fast_CR.go) had the smallest total checked time among the candidates on the initial applications in pass one. On 72 transfer jobs the original took 3.009× and 3.034× as long for the arithmetic alone and 1.219× and 1.254× as long starting from JSON bytes. The selected method met the planned threshold for further integration.

Each factor divides the original sum of per-job medians by the candidate sum. A value above one favors the candidate. Wins and losses refer to individual job medians. Times are sums in microseconds. Arithmetic starts with a validated tree and the parser’s cuts. Checked starts with in-memory JSON and includes decoding, validation, finding cuts and computation.

## One choice on the transfer applications

| Pass | Scope | Positions | Jobs | Original µs | Selected µs | Ratio | Wins | Ties | Losses | Low | High |
| ---: | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | Arithmetic | All | 72 | 337.414 | 112.127 | 3.009× | 64 | 0 | 8 | 0.863× | 17.593× |
| 1 | Arithmetic | 8 | 24 | 72.541 | 11.128 | 6.519× | 24 | 0 | 0 | 3.999× | 14.423× |
| 1 | Arithmetic | 200000 | 24 | 127.622 | 23.959 | 5.327× | 22 | 0 | 2 | 0.941× | 17.593× |
| 1 | Arithmetic | 1000000000000000 | 24 | 137.251 | 77.040 | 1.782× | 18 | 0 | 6 | 0.863× | 6.417× |
| 1 | Checked | All | 72 | 1149.919 | 943.460 | 1.219× | 64 | 1 | 7 | 0.870× | 1.910× |
| 1 | Checked | 8 | 24 | 312.375 | 260.709 | 1.198× | 22 | 0 | 2 | 0.887× | 1.356× |
| 1 | Checked | 200000 | 24 | 376.627 | 282.751 | 1.332× | 22 | 0 | 2 | 0.952× | 1.910× |
| 1 | Checked | 1000000000000000 | 24 | 460.917 | 400.000 | 1.152× | 20 | 1 | 3 | 0.870× | 1.877× |
| 2 | Arithmetic | All | 72 | 337.044 | 111.082 | 3.034× | 66 | 0 | 6 | 0.898× | 13.667× |
| 2 | Arithmetic | 8 | 24 | 68.627 | 11.417 | 6.011× | 24 | 0 | 0 | 3.889× | 12.620× |
| 2 | Arithmetic | 200000 | 24 | 126.083 | 25.043 | 5.035× | 22 | 0 | 2 | 0.922× | 13.667× |
| 2 | Arithmetic | 1000000000000000 | 24 | 142.334 | 74.622 | 1.907× | 20 | 0 | 4 | 0.898× | 6.647× |
| 2 | Checked | All | 72 | 1170.915 | 933.790 | 1.254× | 65 | 0 | 7 | 0.636× | 2.000× |
| 2 | Checked | 8 | 24 | 310.251 | 244.665 | 1.268× | 23 | 0 | 1 | 0.979× | 1.834× |
| 2 | Checked | 200000 | 24 | 404.499 | 282.958 | 1.430× | 24 | 0 | 0 | 1.051× | 2.000× |
| 2 | Checked | 1000000000000000 | 24 | 456.165 | 406.167 | 1.123× | 18 | 0 | 6 | 0.636× | 1.655× |

## Every method in initial selection order

The first four columns of times cover 72 checked jobs each. The next two ratios are for arithmetic alone on the transfer set. The last two columns give the mean heap allocations per transfer call in a separate run.

| Method | Initial 1 µs | Initial 2 µs | Transfer 1 µs | Transfer 2 µs | Arithmetic 1 | Arithmetic 2 | Arithmetic allocs | Checked allocs |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| [CR](solvers/fast_CR.go) | 776.788 | 774.336 | 943.460 | 933.790 | 3.009× | 3.034× | 50.5 | 356.5 |
| [AS](solvers/fast_AS.go) | 779.995 | 758.918 | 960.795 | 930.504 | 3.000× | 3.005× | 46.6 | 352.7 |
| [BT](solvers/fast_BT.go) | 783.205 | 791.246 | 943.668 | 921.374 | 2.980× | 2.991× | 49.7 | 355.7 |
| [AN](solvers/fast_AN.go) | 788.331 | 788.088 | 943.126 | 942.664 | 2.816× | 2.854× | 43.9 | 349.9 |
| [CI](solvers/fast_CI.go) | 794.664 | 773.835 | 962.420 | 946.252 | 2.425× | 2.395× | 66.8 | 372.8 |
| [BW](solvers/fast_BW.go) | 809.499 | 811.411 | 1006.373 | 988.870 | 2.100× | 2.098× | 59.1 | 365.1 |
| [CJ](solvers/fast_CJ.go) | 821.498 | 834.791 | 992.416 | 974.089 | 2.223× | 2.245× | 89.1 | 395.1 |
| [G](solvers/fast_G.go) | 829.624 | 840.081 | 993.132 | 963.957 | 2.191× | 2.213× | 14.8 | 320.8 |
| [R](solvers/fast_R.go) | 831.459 | 851.042 | 1019.661 | 1040.039 | 1.741× | 1.810× | 113.4 | 419.4 |
| [BH](solvers/fast_BH.go) | 835.414 | 841.294 | 988.211 | 1001.956 | 1.981× | 1.954× | 19.0 | 325.0 |
| [V](solvers/fast_V.go) | 838.250 | 828.001 | 994.294 | 1003.003 | 1.895× | 1.908× | 16.0 | 322.0 |
| [BO](solvers/fast_BO.go) | 840.165 | 842.336 | 985.881 | 981.251 | 1.578× | 1.993× | 18.2 | 324.2 |
| [AA](solvers/fast_AA.go) | 840.502 | 841.958 | 1003.878 | 1009.873 | 1.936× | 1.881× | 19.5 | 325.5 |
| [BY](solvers/fast_BY.go) | 845.542 | 841.663 | 1026.795 | 1005.502 | 1.842× | 1.794× | 110.1 | 416.1 |
| [CO](solvers/fast_CO.go) | 847.870 | 864.541 | 1024.036 | 1060.839 | 1.560× | 1.619× | 110.0 | 416.0 |
| [D](solvers/fast_D.go) | 849.458 | 838.873 | 1041.169 | 1013.128 | 1.712× | 1.680× | 74.3 | 380.3 |
| [AM](solvers/fast_AM.go) | 858.086 | 864.128 | 1017.336 | 982.421 | 1.954× | 2.033× | 96.0 | 402.1 |
| [BU](solvers/fast_BU.go) | 858.667 | 865.002 | 1026.670 | 1009.375 | 1.612× | 1.668× | 76.7 | 382.7 |
| [BD](solvers/fast_BD.go) | 865.165 | 880.547 | 1047.211 | 1049.710 | 1.511× | 1.503× | 97.0 | 403.0 |
| [BQ](solvers/fast_BQ.go) | 873.705 | 871.877 | 1029.378 | 1047.669 | 1.610× | 1.537× | 100.3 | 406.3 |
| [AE](solvers/fast_AE.go) | 884.046 | 885.418 | 1037.496 | 1041.875 | 1.568× | 1.537× | 23.8 | 329.8 |
| [AY](solvers/fast_AY.go) | 886.255 | 893.915 | 1060.582 | 1074.545 | 1.420× | 1.411× | 70.7 | 376.8 |
| [BP](solvers/fast_BP.go) | 894.877 | 901.458 | 1098.124 | 1092.330 | 1.305× | 1.305× | 168.1 | 474.1 |
| [BJ](solvers/fast_BJ.go) | 957.867 | 963.625 | 1121.211 | 1154.838 | 1.108× | 1.138× | 151.1 | 457.1 |
| [Original](../main.go) | 967.495 | 972.120 | 1149.919 | 1170.915 | 1.000× | 1.000× | 214.2 | 520.2 |

All 129,600 timed calls returned exact answers. Each job used nine shuffled blocks of 25 methods in two scopes. The second pass reversed both orders. Both runs used one Go test binary on an Apple Silicon Mac. The clock excludes process startup, file access, input generation, formatting and answer checks. Allocation counts use a separate process. A fresh executable launch can have different costs.
