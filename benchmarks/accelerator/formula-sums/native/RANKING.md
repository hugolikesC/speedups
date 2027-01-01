# Whole rankings and timer resolution

[Plans](PLAN.md) · [Structure and command plan](WHOLE.md) · [Resolution check](RESOLUTION.md) · [First readings](measurements) · [64-call readings](precision/measurements)

Every time below sums per-input medians in microseconds, divided by the calls in a sample. Smaller is better. The four times in each table use the same implementation. Initial sets determined the choice in the first pass with one call per sample. Transfer results never change it. In the comparison with the fastest method on the whole transfer set, the counts of individual wins, ties and losses favor the selected method.

## Polynomial reader

There were 7,133 additional checks, 297 initial inputs and 303 transfer inputs. All 24 methods passed.

### 1 call per sample

First and second on the initial first pass were AA and G. The original choice remains AA.

| Transfer pass | Selected | Rank | Fastest | Selected / fastest | Wins / ties / losses |
| ---: | --- | ---: | --- | ---: | ---: |
| 1 | AA | 1 | AA | 1.0000× | 0 / 303 / 0 |
| 2 | AA | 1 | AA | 1.0000× | 0 / 303 / 0 |

| Code | Initial 1 | Initial 2 | Transfer 1 | Transfer 2 | Ranks in that order |
| --- | ---: | ---: | ---: | ---: | --- |
| [AA](solvers/poly_AA.go) | 31.288 | 31.774 | 36.777 | 37.440 | 1 / 1 / 1 / 1 |
| [G](solvers/poly_G.go) | 33.869 | 34.785 | 41.108 | 41.482 | 2 / 2 / 2 / 2 |
| [BQ](solvers/poly_BQ.go) | 37.198 | 37.025 | 44.530 | 44.103 | 3 / 3 / 3 / 3 |
| [BP](solvers/poly_BP.go) | 37.941 | 38.221 | 45.969 | 45.609 | 4 / 4 / 4 / 4 |
| [BU](solvers/poly_BU.go) | 39.282 | 38.583 | 47.108 | 46.738 | 5 / 5 / 5 / 5 |
| [CJ](solvers/poly_CJ.go) | 43.677 | 43.976 | 51.896 | 51.466 | 6 / 6 / 6 / 6 |
| [D](solvers/poly_D.go) | 43.726 | 43.982 | 52.732 | 52.638 | 7 / 7 / 7 / 7 |
| [AY](solvers/poly_AY.go) | 43.748 | 45.164 | 53.245 | 54.205 | 8 / 9 / 8 / 9 |
| [BH](solvers/poly_BH.go) | 44.642 | 46.316 | 54.309 | 54.934 | 9 / 13 / 10 / 11 |
| [AE](solvers/poly_AE.go) | 45.681 | 44.935 | 54.018 | 53.766 | 10 / 8 / 9 / 8 |
| [CR](solvers/poly_CR.go) | 45.726 | 46.175 | 56.683 | 58.981 | 11 / 12 / 15 / 17 |
| [V](solvers/poly_V.go) | 45.839 | 46.060 | 55.436 | 54.527 | 12 / 11 / 11 / 10 |
| [AS](solvers/poly_AS.go) | 46.043 | 46.597 | 56.616 | 57.265 | 13 / 14 / 13 / 14 |
| [AN](solvers/poly_AN.go) | 46.063 | 45.895 | 57.233 | 57.218 | 14 / 10 / 16 / 13 |
| [BJ](solvers/poly_BJ.go) | 47.015 | 47.510 | 56.676 | 57.313 | 15 / 15 / 14 / 15 |
| [BY](solvers/poly_BY.go) | 47.143 | 48.845 | 59.396 | 58.488 | 16 / 17 / 18 / 16 |
| [BD](solvers/poly_BD.go) | 47.685 | 48.605 | 56.388 | 56.980 | 17 / 16 / 12 / 12 |
| [BO](solvers/poly_BO.go) | 48.501 | 49.299 | 59.486 | 59.071 | 18 / 18 / 19 / 18 |
| [R](solvers/poly_R.go) | 48.971 | 50.091 | 58.975 | 59.893 | 19 / 20 / 17 / 19 |
| [CO](solvers/poly_CO.go) | 50.068 | 50.985 | 60.523 | 60.976 | 20 / 21 / 20 / 20 |
| [CI](solvers/poly_CI.go) | 50.214 | 49.546 | 64.840 | 64.258 | 21 / 19 / 23 / 22 |
| [AM](solvers/poly_AM.go) | 50.428 | 52.185 | 61.139 | 65.427 | 22 / 23 / 21 / 23 |
| [BT](solvers/poly_BT.go) | 51.640 | 51.634 | 61.597 | 61.775 | 23 / 22 / 22 / 21 |
| [BW](solvers/poly_BW.go) | 55.006 | 55.338 | 69.877 | 71.840 | 24 / 24 / 24 / 24 |

### 64 calls per sample

First and second on the initial first pass were AA and BP. The original choice remains AA.

| Transfer pass | Selected | Rank | Fastest | Selected / fastest | Wins / ties / losses |
| ---: | --- | ---: | --- | ---: | ---: |
| 1 | AA | 1 | AA | 1.0000× | 0 / 303 / 0 |
| 2 | AA | 1 | AA | 1.0000× | 0 / 303 / 0 |

| Code | Initial 1 | Initial 2 | Transfer 1 | Transfer 2 | Ranks in that order |
| --- | ---: | ---: | ---: | ---: | --- |
| [AA](solvers/poly_AA.go) | 26.408 | 21.560 | 32.813 | 26.012 | 1 / 1 / 1 / 1 |
| [BP](solvers/poly_BP.go) | 30.415 | 25.714 | 39.913 | 31.977 | 2 / 3 / 3 / 4 |
| [G](solvers/poly_G.go) | 30.910 | 25.380 | 39.071 | 31.024 | 3 / 2 / 2 / 2 |
| [BQ](solvers/poly_BQ.go) | 33.646 | 26.958 | 44.119 | 31.674 | 4 / 4 / 4 / 3 |
| [BU](solvers/poly_BU.go) | 34.152 | 27.492 | 46.863 | 34.656 | 5 / 5 / 5 / 5 |
| [CJ](solvers/poly_CJ.go) | 41.344 | 32.236 | 54.745 | 39.248 | 6 / 6 / 7 / 6 |
| [AY](solvers/poly_AY.go) | 41.517 | 32.917 | 51.457 | 40.176 | 7 / 8 / 6 / 8 |
| [D](solvers/poly_D.go) | 42.550 | 32.642 | 55.398 | 40.270 | 8 / 7 / 10 / 9 |
| [V](solvers/poly_V.go) | 42.759 | 33.377 | 54.842 | 40.595 | 9 / 10 / 8 / 10 |
| [AE](solvers/poly_AE.go) | 42.819 | 33.084 | 55.143 | 40.126 | 10 / 9 / 9 / 7 |
| [AS](solvers/poly_AS.go) | 43.663 | 34.187 | 58.006 | 43.355 | 11 / 12 / 11 / 14 |
| [BJ](solvers/poly_BJ.go) | 44.207 | 34.696 | 58.066 | 42.928 | 12 / 13 / 12 / 13 |
| [AN](solvers/poly_AN.go) | 45.149 | 33.970 | 62.680 | 42.665 | 13 / 11 / 16 / 11 |
| [BD](solvers/poly_BD.go) | 46.085 | 35.829 | 59.376 | 43.622 | 14 / 16 / 14 / 15 |
| [CR](solvers/poly_CR.go) | 46.753 | 36.660 | 63.794 | 44.744 | 15 / 18 / 18 / 16 |
| [R](solvers/poly_R.go) | 47.098 | 36.296 | 62.911 | 44.913 | 16 / 17 / 17 / 17 |
| [BH](solvers/poly_BH.go) | 47.100 | 34.983 | 58.122 | 42.669 | 17 / 15 / 13 / 12 |
| [CI](solvers/poly_CI.go) | 47.176 | 37.544 | 64.955 | 50.234 | 18 / 20 / 20 / 22 |
| [CO](solvers/poly_CO.go) | 47.452 | 36.880 | 62.560 | 46.183 | 19 / 19 / 15 / 19 |
| [BY](solvers/poly_BY.go) | 49.642 | 34.800 | 64.229 | 45.870 | 20 / 14 / 19 / 18 |
| [BO](solvers/poly_BO.go) | 50.285 | 38.094 | 65.082 | 48.289 | 21 / 21 / 21 / 20 |
| [BT](solvers/poly_BT.go) | 51.412 | 39.650 | 66.593 | 48.925 | 22 / 23 / 23 / 21 |
| [AM](solvers/poly_AM.go) | 52.137 | 38.566 | 65.612 | 50.572 | 23 / 22 / 22 / 23 |
| [BW](solvers/poly_BW.go) | 56.673 | 46.171 | 75.633 | 58.451 | 24 / 24 / 24 / 24 |

## Conditional prices

There were 4,520 additional checks, 96 initial inputs and 96 transfer inputs. All 24 methods passed.

### 1 call per sample

First and second on the initial first pass were CO and V. The original choice remains CO.

| Transfer pass | Selected | Rank | Fastest | Selected / fastest | Wins / ties / losses |
| ---: | --- | ---: | --- | ---: | ---: |
| 1 | CO | 1 | CO | 1.0000× | 0 / 96 / 0 |
| 2 | CO | 1 | CO | 1.0000× | 0 / 96 / 0 |

| Code | Initial 1 | Initial 2 | Transfer 1 | Transfer 2 | Ranks in that order |
| --- | ---: | ---: | ---: | ---: | --- |
| [CO](rates/rate_CO.go) | 6.833 | 6.505 | 6.422 | 6.793 | 1 / 1 / 1 / 1 |
| [V](rates/rate_V.go) | 7.586 | 7.550 | 7.672 | 7.883 | 2 / 2 / 3 / 4 |
| [BJ](rates/rate_BJ.go) | 7.620 | 7.831 | 7.540 | 7.421 | 3 / 5 / 2 / 2 |
| [BD](rates/rate_BD.go) | 7.885 | 7.799 | 7.928 | 8.250 | 4 / 4 / 7 / 9 |
| [BT](rates/rate_BT.go) | 7.919 | 8.003 | 8.047 | 8.259 | 5 / 8 / 11 / 11 |
| [AS](rates/rate_AS.go) | 8.001 | 8.167 | 8.212 | 8.255 | 6 / 10 / 13 / 10 |
| [G](rates/rate_G.go) | 8.043 | 8.128 | 7.882 | 7.928 | 7 / 9 / 5 / 5 |
| [BO](rates/rate_BO.go) | 8.046 | 7.708 | 7.921 | 7.841 | 8 / 3 / 6 / 3 |
| [AA](rates/rate_AA.go) | 8.049 | 7.877 | 8.007 | 8.082 | 9 / 6 / 9 / 6 |
| [BH](rates/rate_BH.go) | 8.054 | 8.178 | 8.011 | 8.174 | 10 / 11 / 10 / 7 |
| [CJ](rates/rate_CJ.go) | 8.169 | 7.919 | 7.795 | 8.289 | 11 / 7 / 4 / 12 |
| [CI](rates/rate_CI.go) | 8.335 | 8.418 | 8.134 | 8.214 | 12 / 13 / 12 / 8 |
| [BQ](rates/rate_BQ.go) | 8.416 | 8.217 | 7.968 | 8.630 | 13 / 12 / 8 / 13 |
| [BY](rates/rate_BY.go) | 8.796 | 8.919 | 8.345 | 8.714 | 14 / 16 / 14 / 14 |
| [BU](rates/rate_BU.go) | 8.834 | 8.549 | 9.081 | 8.880 | 15 / 14 / 17 / 15 |
| [BP](rates/rate_BP.go) | 8.837 | 8.756 | 8.676 | 8.881 | 16 / 15 / 15 / 16 |
| [AM](rates/rate_AM.go) | 9.085 | 9.003 | 9.248 | 9.253 | 17 / 17 / 18 / 17 |
| [AY](rates/rate_AY.go) | 9.124 | 9.009 | 8.877 | 9.288 | 18 / 18 / 16 / 18 |
| [AE](rates/rate_AE.go) | 9.295 | 9.548 | 9.378 | 10.042 | 19 / 19 / 19 / 20 |
| [D](rates/rate_D.go) | 10.167 | 9.880 | 9.967 | 9.967 | 20 / 20 / 20 / 19 |
| [BW](rates/rate_BW.go) | 11.253 | 10.919 | 11.174 | 11.334 | 21 / 21 / 21 / 21 |
| [R](rates/rate_R.go) | 18.082 | 17.712 | 17.215 | 17.416 | 22 / 22 / 22 / 22 |
| [AN](rates/rate_AN.go) | 19.874 | 19.122 | 18.634 | 19.373 | 23 / 23 / 23 / 23 |
| [CR](rates/rate_CR.go) | 20.832 | 20.626 | 20.927 | 21.166 | 24 / 24 / 24 / 24 |

### 64 calls per sample

First and second on the initial first pass were CO and BJ. The original choice remains CO.

| Transfer pass | Selected | Rank | Fastest | Selected / fastest | Wins / ties / losses |
| ---: | --- | ---: | --- | ---: | ---: |
| 1 | CO | 1 | CO | 1.0000× | 0 / 96 / 0 |
| 2 | CO | 1 | CO | 1.0000× | 0 / 96 / 0 |

| Code | Initial 1 | Initial 2 | Transfer 1 | Transfer 2 | Ranks in that order |
| --- | ---: | ---: | ---: | ---: | --- |
| [CO](rates/rate_CO.go) | 5.166 | 5.287 | 5.173 | 5.149 | 1 / 1 / 1 / 1 |
| [BJ](rates/rate_BJ.go) | 5.482 | 5.549 | 5.394 | 5.434 | 2 / 2 / 2 / 2 |
| [G](rates/rate_G.go) | 5.766 | 5.861 | 5.736 | 5.734 | 3 / 3 / 3 / 3 |
| [V](rates/rate_V.go) | 5.887 | 6.045 | 5.910 | 5.908 | 4 / 4 / 4 / 4 |
| [BD](rates/rate_BD.go) | 5.934 | 6.049 | 6.038 | 6.001 | 5 / 5 / 8 / 6 |
| [AA](rates/rate_AA.go) | 5.947 | 6.077 | 5.958 | 5.954 | 6 / 6 / 5 / 5 |
| [CI](rates/rate_CI.go) | 5.980 | 6.128 | 5.979 | 6.020 | 7 / 8 / 6 / 7 |
| [AS](rates/rate_AS.go) | 6.008 | 6.183 | 6.074 | 6.103 | 8 / 9 / 10 / 10 |
| [BT](rates/rate_BT.go) | 6.015 | 6.093 | 6.001 | 6.072 | 9 / 7 / 7 / 8 |
| [BO](rates/rate_BO.go) | 6.042 | 6.212 | 6.061 | 6.101 | 10 / 10 / 9 / 9 |
| [CJ](rates/rate_CJ.go) | 6.245 | 6.315 | 6.176 | 6.186 | 11 / 11 / 11 / 11 |
| [BU](rates/rate_BU.go) | 6.274 | 6.378 | 6.255 | 6.261 | 12 / 12 / 13 / 13 |
| [BH](rates/rate_BH.go) | 6.298 | 6.397 | 6.202 | 6.189 | 13 / 13 / 12 / 12 |
| [BQ](rates/rate_BQ.go) | 6.359 | 6.512 | 6.374 | 6.376 | 14 / 14 / 14 / 14 |
| [AM](rates/rate_AM.go) | 6.548 | 6.660 | 6.636 | 6.601 | 15 / 15 / 15 / 15 |
| [BY](rates/rate_BY.go) | 6.727 | 6.781 | 6.641 | 6.657 | 16 / 16 / 16 / 16 |
| [BP](rates/rate_BP.go) | 6.791 | 6.884 | 6.785 | 6.659 | 17 / 17 / 17 / 17 |
| [AE](rates/rate_AE.go) | 6.837 | 6.901 | 6.788 | 6.753 | 18 / 18 / 18 / 18 |
| [AY](rates/rate_AY.go) | 6.967 | 7.153 | 6.883 | 6.889 | 19 / 19 / 19 / 19 |
| [D](rates/rate_D.go) | 8.098 | 8.185 | 8.104 | 8.101 | 20 / 20 / 20 / 20 |
| [BW](rates/rate_BW.go) | 9.112 | 9.258 | 9.186 | 9.152 | 21 / 21 / 21 / 21 |
| [R](rates/rate_R.go) | 15.331 | 16.081 | 15.158 | 14.731 | 22 / 22 / 22 / 22 |
| [AN](rates/rate_AN.go) | 17.841 | 18.316 | 18.097 | 16.674 | 23 / 23 / 23 / 23 |
| [CR](rates/rate_CR.go) | 19.246 | 19.854 | 18.986 | 18.314 | 24 / 24 / 24 / 24 |

## Structure

There were 6,654 additional checks, 72 initial inputs and 72 transfer inputs. All 24 methods passed.

### 1 call per sample

First and second on the initial first pass were BD and BH. The original choice remains BD.

| Transfer pass | Selected | Rank | Fastest | Selected / fastest | Wins / ties / losses |
| ---: | --- | ---: | --- | ---: | ---: |
| 1 | BD | 10 | BH | 1.1311× | 7 / 29 / 36 |
| 2 | BD | 11 | AY | 1.1375× | 8 / 29 / 35 |

| Code | Initial 1 | Initial 2 | Transfer 1 | Transfer 2 | Ranks in that order |
| --- | ---: | ---: | ---: | ---: | --- |
| [BD](structure/split_BD.go) | 10.006 | 10.011 | 14.382 | 14.424 | 1 / 1 / 10 / 11 |
| [BH](structure/split_BH.go) | 10.173 | 10.254 | 12.715 | 12.707 | 2 / 2 / 1 / 2 |
| [BJ](structure/split_BJ.go) | 10.670 | 10.586 | 13.216 | 13.172 | 3 / 3 / 3 / 5 |
| [AY](structure/split_AY.go) | 10.760 | 10.670 | 13.383 | 12.680 | 4 / 4 / 4 / 1 |
| [D](structure/split_D.go) | 10.876 | 11.041 | 13.674 | 13.254 | 5 / 7 / 5 / 6 |
| [CI](structure/split_CI.go) | 10.960 | 10.962 | 13.135 | 13.132 | 6 / 6 / 2 / 4 |
| [G](structure/split_G.go) | 11.088 | 10.756 | 13.883 | 13.131 | 7 / 5 / 8 / 3 |
| [BT](structure/split_BT.go) | 11.292 | 11.172 | 13.876 | 13.671 | 8 / 8 / 7 / 9 |
| [AA](structure/split_AA.go) | 11.336 | 11.297 | 13.680 | 13.588 | 9 / 10 / 6 / 8 |
| [BP](structure/split_BP.go) | 11.417 | 11.209 | 13.967 | 13.427 | 10 / 9 / 9 / 7 |
| [BQ](structure/split_BQ.go) | 11.676 | 11.460 | 16.636 | 16.422 | 11 / 11 / 16 / 16 |
| [CO](structure/split_CO.go) | 12.047 | 11.833 | 16.710 | 16.670 | 12 / 12 / 17 / 17 |
| [AS](structure/split_AS.go) | 12.173 | 12.166 | 17.293 | 16.962 | 13 / 16 / 18 / 19 |
| [AM](structure/split_AM.go) | 12.255 | 12.130 | 14.550 | 13.968 | 14 / 15 / 11 / 10 |
| [R](structure/split_R.go) | 12.297 | 11.965 | 17.629 | 17.172 | 15 / 13 / 20 / 20 |
| [CJ](structure/split_CJ.go) | 12.333 | 12.128 | 17.462 | 16.758 | 16 / 14 / 19 / 18 |
| [BY](structure/split_BY.go) | 13.130 | 12.586 | 19.133 | 19.171 | 17 / 17 / 21 / 21 |
| [BW](structure/split_BW.go) | 13.168 | 13.339 | 15.465 | 14.753 | 18 / 20 / 12 / 12 |
| [CR](structure/split_CR.go) | 13.172 | 12.880 | 20.339 | 19.295 | 19 / 18 / 23 / 23 |
| [V](structure/split_V.go) | 13.208 | 13.090 | 20.424 | 19.717 | 20 / 19 / 24 / 24 |
| [BU](structure/split_BU.go) | 13.381 | 13.666 | 19.919 | 19.253 | 21 / 23 / 22 / 22 |
| [AE](structure/split_AE.go) | 13.717 | 13.636 | 15.917 | 15.625 | 22 / 22 / 14 / 13 |
| [AN](structure/split_AN.go) | 13.921 | 13.626 | 15.876 | 15.667 | 23 / 21 / 13 / 14 |
| [BO](structure/split_BO.go) | 14.251 | 13.802 | 16.588 | 15.913 | 24 / 24 / 15 / 15 |

### 64 calls per sample

First and second on the initial first pass were BD and BH. The original choice remains BD.

| Transfer pass | Selected | Rank | Fastest | Selected / fastest | Wins / ties / losses |
| ---: | --- | ---: | --- | ---: | ---: |
| 1 | BD | 9 | CI | 1.1076× | 23 / 0 / 49 |
| 2 | BD | 9 | BH | 1.0740× | 30 / 0 / 42 |

| Code | Initial 1 | Initial 2 | Transfer 1 | Transfer 2 | Ranks in that order |
| --- | ---: | ---: | ---: | ---: | --- |
| [BD](structure/split_BD.go) | 7.025 | 7.179 | 10.907 | 10.898 | 1 / 1 / 9 / 9 |
| [BH](structure/split_BH.go) | 7.514 | 7.991 | 9.998 | 10.147 | 2 / 2 / 2 / 1 |
| [CI](structure/split_CI.go) | 7.944 | 8.100 | 9.847 | 10.210 | 3 / 5 / 1 / 4 |
| [AY](structure/split_AY.go) | 7.957 | 8.005 | 10.345 | 10.370 | 4 / 4 / 7 / 6 |
| [AA](structure/split_AA.go) | 7.978 | 8.002 | 10.188 | 10.190 | 5 / 3 / 4 / 3 |
| [BJ](structure/split_BJ.go) | 8.171 | 8.225 | 10.279 | 10.370 | 6 / 6 / 5 / 5 |
| [G](structure/split_G.go) | 8.214 | 8.399 | 10.359 | 10.150 | 7 / 8 / 8 / 2 |
| [BP](structure/split_BP.go) | 8.233 | 8.307 | 10.299 | 10.454 | 8 / 7 / 6 / 7 |
| [D](structure/split_D.go) | 8.282 | 8.596 | 10.150 | 10.579 | 9 / 11 / 3 / 8 |
| [BQ](structure/split_BQ.go) | 8.446 | 8.529 | 12.994 | 12.796 | 10 / 10 / 16 / 16 |
| [R](structure/split_R.go) | 8.542 | 8.474 | 13.339 | 13.598 | 11 / 9 / 18 / 18 |
| [BT](structure/split_BT.go) | 8.837 | 8.675 | 11.477 | 11.229 | 12 / 12 / 10 / 10 |
| [CJ](structure/split_CJ.go) | 8.887 | 8.913 | 13.064 | 13.130 | 13 / 13 / 17 / 17 |
| [CO](structure/split_CO.go) | 8.949 | 8.973 | 13.669 | 13.759 | 14 / 14 / 19 / 19 |
| [CR](structure/split_CR.go) | 9.666 | 9.760 | 16.027 | 16.099 | 15 / 16 / 23 / 22 |
| [BW](structure/split_BW.go) | 9.686 | 9.967 | 11.790 | 11.847 | 16 / 18 / 11 / 11 |
| [BY](structure/split_BY.go) | 9.718 | 9.822 | 14.800 | 14.703 | 17 / 17 / 20 / 20 |
| [AN](structure/split_AN.go) | 9.890 | 10.057 | 12.199 | 12.152 | 18 / 19 / 12 / 13 |
| [AS](structure/split_AS.go) | 9.919 | 10.113 | 14.818 | 14.741 | 19 / 20 / 21 / 21 |
| [V](structure/split_V.go) | 10.050 | 9.753 | 16.044 | 16.158 | 20 / 15 / 24 / 24 |
| [BU](structure/split_BU.go) | 10.330 | 10.824 | 15.566 | 16.141 | 21 / 22 / 22 / 23 |
| [AM](structure/split_AM.go) | 10.548 | 10.413 | 12.452 | 12.070 | 22 / 21 / 14 / 12 |
| [AE](structure/split_AE.go) | 11.024 | 10.908 | 12.299 | 12.580 | 23 / 23 / 13 / 14 |
| [BO](structure/split_BO.go) | 11.161 | 11.109 | 12.864 | 12.741 | 24 / 24 / 15 / 15 |
