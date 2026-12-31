# Batching different calculations in a single launch

[Design](DESIGN.md) · [Audit](audit.py) · [First pass](measurements/commands-1.jsonl) · [Reverse pass](measurements/commands-2.jsonl)

Thirty-two individual Go commands took 30.668× and 30.696× as long as one packet in the two passes. The mean of job medians fell from 306.623 and 307.404 ms to 9.998 and 10.015 ms. For eight requests the ratios were 7.786× and 7.504×. For a single request they were 1.020× and 1.035×. These are startup savings on small calculations that were already available together. A computation did not become thirty times faster inside the process.

The installed Python accelerator running all 32 in one fresh process took 5.243× and 4.693× as long as the batch program. Tailored Python implementations using one process took 4.622× and 4.295× as long. All 3,600 timed batches matched the full sequence of expected outputs. They used 12,720 fresh processes, including 9,840 individual Go invocations.

## What was measured

B runs one Go packet. S starts the individual Go program once per request, serially, on separate prepared files. P uses the installed 0.27.0 wheel. D uses direct Python code. X is an independently written Python solution for the application. All three Python methods run the entire batch in one process and read the same file as B. D and X already know the formulas.

Both passes used the same Apple Silicon Mac and binaries. The Python versions were 3.13.18 and 3.15.3. Each of 24 reserved applications ran at three sizes with five shuffled blocks. The second pass reversed the job and method orders. Timing includes process startup, reading prepared files, computing, capturing output and exit. Generation, creating the files, software installation and parent-side result checks are separate. Files may be cached. These runs exclude waiting for a batch to fill.

## Targets

S must take at least four times as long at eight requests and sixteen times at 32 with no individual losses. For one request B must stay within 10% of S in total or be faster. Against P, D and X require a twofold advantage and no loss over 10%. Both passes must qualify.

| Requests | S | P | D | X |
| ---: | --- | --- | --- | --- |
| 1 | Yes | Yes | Yes | Yes |
| 8 | Yes | Yes | Yes | Yes |
| 32 | Yes | Yes | Yes | Yes |

## Per-size results

Divide the sum of rival medians by the sum of B medians for the same jobs. A ratio above one favors B. Low and high are the individual extremes. Each row contains 24 applications.

| Pass | Requests | Rival | B ms | Rival ms | Ratio | Wins | Ties | Losses | Low | High |
| ---: | ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | 1 | S | 232.830 | 237.404 | 1.020× | 16 | 0 | 8 | 0.726× | 1.202× |
| 1 | 1 | P | 232.830 | 1103.874 | 4.741× | 24 | 0 | 0 | 3.621× | 5.955× |
| 1 | 1 | D | 232.830 | 1072.302 | 4.606× | 24 | 0 | 0 | 3.325× | 5.436× |
| 1 | 1 | X | 232.830 | 1091.672 | 4.689× | 24 | 0 | 0 | 3.497× | 5.590× |
| 1 | 8 | S | 233.376 | 1817.119 | 7.786× | 24 | 0 | 0 | 6.418× | 9.081× |
| 1 | 8 | P | 233.376 | 1206.465 | 5.170× | 24 | 0 | 0 | 4.297× | 6.049× |
| 1 | 8 | D | 233.376 | 1107.619 | 4.746× | 24 | 0 | 0 | 3.701× | 6.100× |
| 1 | 8 | X | 233.376 | 1088.586 | 4.665× | 24 | 0 | 0 | 3.565× | 5.692× |
| 1 | 32 | S | 239.954 | 7358.956 | 30.668× | 24 | 0 | 0 | 23.426× | 38.445× |
| 1 | 32 | P | 239.954 | 1258.192 | 5.243× | 24 | 0 | 0 | 4.064× | 6.780× |
| 1 | 32 | D | 239.954 | 1130.348 | 4.711× | 24 | 0 | 0 | 3.196× | 5.900× |
| 1 | 32 | X | 239.954 | 1109.078 | 4.622× | 24 | 0 | 0 | 3.474× | 6.410× |
| 2 | 1 | S | 241.627 | 250.001 | 1.035× | 13 | 0 | 11 | 0.894× | 1.422× |
| 2 | 1 | P | 241.627 | 1054.780 | 4.365× | 24 | 0 | 0 | 3.057× | 5.421× |
| 2 | 1 | D | 241.627 | 1035.170 | 4.284× | 24 | 0 | 0 | 2.872× | 5.615× |
| 2 | 1 | X | 241.627 | 1025.558 | 4.244× | 24 | 0 | 0 | 3.005× | 5.317× |
| 2 | 8 | S | 244.024 | 1831.182 | 7.504× | 24 | 0 | 0 | 6.010× | 9.214× |
| 2 | 8 | P | 244.024 | 1122.485 | 4.600× | 24 | 0 | 0 | 3.750× | 5.377× |
| 2 | 8 | D | 244.024 | 1026.270 | 4.206× | 24 | 0 | 0 | 3.423× | 4.927× |
| 2 | 8 | X | 244.024 | 1019.135 | 4.176× | 24 | 0 | 0 | 3.250× | 5.460× |
| 2 | 32 | S | 240.350 | 7377.692 | 30.696× | 24 | 0 | 0 | 22.160× | 39.862× |
| 2 | 32 | P | 240.350 | 1128.070 | 4.693× | 24 | 0 | 0 | 3.379× | 5.840× |
| 2 | 32 | D | 240.350 | 1038.481 | 4.321× | 24 | 0 | 0 | 3.094× | 5.445× |
| 2 | 32 | X | 240.350 | 1032.182 | 4.295× | 24 | 0 | 0 | 3.061× | 6.694× |

## Pass 1 medians in milliseconds

| App | Requests | Bytes | B | S | P | D | X |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| [D](new/D/README.md) | 1 | 244 | 8.536 | 9.111 | 38.393 | 41.580 | [39.945](specialists/D/README.md) |
| [G](new/G/README.md) | 1 | 103 | 13.120 | 9.530 | 48.490 | 44.671 | [45.879](specialists/G/README.md) |
| [R](new/R/README.md) | 1 | 236 | 9.812 | 9.213 | 42.137 | 45.072 | [43.304](specialists/R/README.md) |
| [V](new/V/README.md) | 1 | 409 | 10.098 | 10.604 | 47.193 | 45.100 | [51.309](specialists/V/README.md) |
| [AA](new/AA/README.md) | 1 | 356 | 9.580 | 11.514 | 46.534 | 46.423 | [46.039](specialists/AA/README.md) |
| [AE](new/AE/README.md) | 1 | 188 | 14.407 | 15.194 | 52.165 | 47.909 | [55.755](specialists/AE/README.md) |
| [AM](new/AM/README.md) | 1 | 236 | 8.500 | 10.110 | 50.616 | 44.759 | [43.609](specialists/AM/README.md) |
| [AN](new/AN/README.md) | 1 | 228 | 8.838 | 8.786 | 40.908 | 42.550 | [44.595](specialists/AN/README.md) |
| [AS](new/AS/README.md) | 1 | 132 | 9.136 | 9.862 | 50.865 | 44.030 | [51.072](specialists/AS/README.md) |
| [AY](new/AY/README.md) | 1 | 113 | 8.726 | 9.135 | 40.669 | 45.548 | [47.186](specialists/AY/README.md) |
| [BD](new/BD/README.md) | 1 | 248 | 8.765 | 9.343 | 46.570 | 40.749 | [44.538](specialists/BD/README.md) |
| [BH](new/BH/README.md) | 1 | 226 | 9.027 | 8.395 | 43.067 | 41.269 | [40.806](specialists/BH/README.md) |
| [BJ](new/BJ/README.md) | 1 | 62 | 10.035 | 8.629 | 48.944 | 49.268 | [42.033](specialists/BJ/README.md) |
| [BO](new/BO/README.md) | 1 | 45 | 9.160 | 8.834 | 42.708 | 44.645 | [43.661](specialists/BO/README.md) |
| [BP](new/BP/README.md) | 1 | 69 | 9.021 | 9.138 | 44.757 | 43.143 | [45.855](specialists/BP/README.md) |
| [BQ](new/BQ/README.md) | 1 | 247 | 8.916 | 8.256 | 40.647 | 41.082 | [39.390](specialists/BQ/README.md) |
| [BT](new/BT/README.md) | 1 | 173 | 10.193 | 11.488 | 48.849 | 48.484 | [45.740](specialists/BT/README.md) |
| [BU](new/BU/README.md) | 1 | 165 | 8.683 | 9.191 | 42.235 | 43.667 | [44.458](specialists/BU/README.md) |
| [BW](new/BW/README.md) | 1 | 325 | 8.790 | 8.852 | 44.234 | 42.563 | [42.038](specialists/BW/README.md) |
| [BY](new/BY/README.md) | 1 | 146 | 12.526 | 13.145 | 53.008 | 45.078 | [46.458](specialists/BY/README.md) |
| [CI](new/CI/README.md) | 1 | 103 | 9.843 | 9.530 | 44.211 | 43.904 | [44.566](specialists/CI/README.md) |
| [CJ](new/CJ/README.md) | 1 | 411 | 9.497 | 10.033 | 50.920 | 45.847 | [48.615](specialists/CJ/README.md) |
| [CO](new/CO/README.md) | 1 | 348 | 8.441 | 9.048 | 45.656 | 45.890 | [43.604](specialists/CO/README.md) |
| [CR](new/CR/README.md) | 1 | 112 | 9.180 | 10.463 | 50.098 | 49.072 | [51.217](specialists/CR/README.md) |
| [D](new/D/README.md) | 8 | 1811 | 11.357 | 72.889 | 49.435 | 45.811 | [44.219](specialists/D/README.md) |
| [G](new/G/README.md) | 8 | 1942 | 9.354 | 76.145 | 52.028 | 47.800 | [43.377](specialists/G/README.md) |
| [R](new/R/README.md) | 8 | 1824 | 10.009 | 75.632 | 49.738 | 47.919 | [46.843](specialists/R/README.md) |
| [V](new/V/README.md) | 8 | 1886 | 9.259 | 82.393 | 54.249 | 45.102 | [50.642](specialists/V/README.md) |
| [AA](new/AA/README.md) | 8 | 1737 | 8.919 | 74.350 | 51.016 | 47.706 | [44.194](specialists/AA/README.md) |
| [AE](new/AE/README.md) | 8 | 2172 | 9.128 | 70.081 | 47.390 | 41.944 | [45.659](specialists/AE/README.md) |
| [AM](new/AM/README.md) | 8 | 1628 | 11.247 | 84.955 | 50.225 | 43.551 | [45.300](specialists/AM/README.md) |
| [AN](new/AN/README.md) | 8 | 1610 | 9.658 | 82.207 | 53.581 | 58.915 | [47.145](specialists/AN/README.md) |
| [AS](new/AS/README.md) | 8 | 1758 | 9.499 | 70.947 | 51.553 | 43.410 | [43.291](specialists/AS/README.md) |
| [AY](new/AY/README.md) | 8 | 1530 | 8.810 | 76.326 | 46.719 | 46.464 | [42.970](specialists/AY/README.md) |
| [BD](new/BD/README.md) | 8 | 1717 | 8.166 | 71.211 | 46.700 | 42.179 | [41.200](specialists/BD/README.md) |
| [BH](new/BH/README.md) | 8 | 1429 | 9.145 | 72.403 | 48.662 | 42.883 | [43.611](specialists/BH/README.md) |
| [BJ](new/BJ/README.md) | 8 | 1453 | 10.586 | 85.572 | 51.307 | 53.987 | [44.591](specialists/BJ/README.md) |
| [BO](new/BO/README.md) | 8 | 2006 | 9.468 | 70.026 | 49.528 | 43.880 | [42.887](specialists/BO/README.md) |
| [BP](new/BP/README.md) | 8 | 2458 | 9.128 | 82.887 | 52.666 | 46.854 | [46.542](specialists/BP/README.md) |
| [BQ](new/BQ/README.md) | 8 | 1538 | 9.524 | 80.494 | 50.518 | 45.503 | [43.820](specialists/BQ/README.md) |
| [BT](new/BT/README.md) | 8 | 1638 | 11.134 | 72.093 | 48.007 | 48.839 | [51.124](specialists/BT/README.md) |
| [BU](new/BU/README.md) | 8 | 1391 | 9.795 | 71.588 | 50.526 | 44.815 | [43.936](specialists/BU/README.md) |
| [BW](new/BW/README.md) | 8 | 1563 | 10.600 | 80.031 | 53.125 | 47.168 | [50.563](specialists/BW/README.md) |
| [BY](new/BY/README.md) | 8 | 2381 | 12.259 | 79.678 | 52.683 | 45.366 | [43.707](specialists/BY/README.md) |
| [CI](new/CI/README.md) | 8 | 1971 | 8.647 | 68.279 | 45.094 | 43.395 | [39.752](specialists/CI/README.md) |
| [CJ](new/CJ/README.md) | 8 | 1644 | 8.791 | 74.117 | 53.174 | 46.432 | [50.039](specialists/CJ/README.md) |
| [CO](new/CO/README.md) | 8 | 2035 | 9.441 | 71.162 | 53.393 | 44.856 | [44.355](specialists/CO/README.md) |
| [CR](new/CR/README.md) | 8 | 1609 | 9.450 | 71.651 | 45.146 | 42.840 | [48.820](specialists/CR/README.md) |
| [D](new/D/README.md) | 32 | 7175 | 10.315 | 292.603 | 50.822 | 46.442 | [41.786](specialists/D/README.md) |
| [G](new/G/README.md) | 32 | 8463 | 9.271 | 314.369 | 50.809 | 48.291 | [50.128](specialists/G/README.md) |
| [R](new/R/README.md) | 32 | 6661 | 13.510 | 316.491 | 54.902 | 43.181 | [46.935](specialists/R/README.md) |
| [V](new/V/README.md) | 32 | 8063 | 9.444 | 317.313 | 51.266 | 48.442 | [46.896](specialists/V/README.md) |
| [AA](new/AA/README.md) | 32 | 7407 | 9.091 | 325.140 | 52.762 | 48.345 | [48.987](specialists/AA/README.md) |
| [AE](new/AE/README.md) | 32 | 7520 | 9.130 | 277.214 | 57.226 | 47.408 | [42.828](specialists/AE/README.md) |
| [AM](new/AM/README.md) | 32 | 7285 | 11.242 | 297.707 | 51.909 | 44.657 | [43.980](specialists/AM/README.md) |
| [AN](new/AN/README.md) | 32 | 6137 | 10.363 | 294.237 | 54.424 | 44.200 | [42.912](specialists/AN/README.md) |
| [AS](new/AS/README.md) | 32 | 7308 | 10.904 | 321.970 | 51.428 | 46.308 | [49.292](specialists/AS/README.md) |
| [AY](new/AY/README.md) | 32 | 6448 | 10.127 | 295.211 | 49.311 | 46.479 | [48.297](specialists/AY/README.md) |
| [BD](new/BD/README.md) | 32 | 6485 | 9.994 | 284.454 | 51.270 | 47.679 | [45.743](specialists/BD/README.md) |
| [BH](new/BH/README.md) | 32 | 6461 | 11.256 | 325.906 | 52.599 | 45.773 | [44.459](specialists/BH/README.md) |
| [BJ](new/BJ/README.md) | 32 | 6278 | 8.362 | 277.560 | 49.031 | 46.288 | [44.879](specialists/BJ/README.md) |
| [BO](new/BO/README.md) | 32 | 7627 | 10.783 | 300.164 | 49.805 | 44.893 | [43.030](specialists/BO/README.md) |
| [BP](new/BP/README.md) | 32 | 8509 | 10.402 | 311.658 | 55.490 | 50.013 | [48.803](specialists/BP/README.md) |
| [BQ](new/BQ/README.md) | 32 | 7567 | 10.094 | 328.419 | 52.650 | 45.889 | [48.326](specialists/BQ/README.md) |
| [BT](new/BT/README.md) | 32 | 6549 | 9.520 | 333.266 | 53.648 | 45.717 | [48.831](specialists/BT/README.md) |
| [BU](new/BU/README.md) | 32 | 5734 | 9.893 | 307.538 | 54.936 | 45.350 | [44.105](specialists/BU/README.md) |
| [BW](new/BW/README.md) | 32 | 6466 | 9.146 | 286.873 | 48.481 | 46.097 | [44.576](specialists/BW/README.md) |
| [BY](new/BY/README.md) | 32 | 8373 | 9.533 | 305.006 | 52.617 | 56.248 | [43.025](specialists/BY/README.md) |
| [CI](new/CI/README.md) | 32 | 7425 | 8.727 | 335.524 | 59.174 | 48.767 | [55.940](specialists/CI/README.md) |
| [CJ](new/CJ/README.md) | 32 | 8721 | 9.986 | 313.024 | 54.185 | 54.746 | [48.195](specialists/CJ/README.md) |
| [CO](new/CO/README.md) | 32 | 7066 | 10.314 | 307.287 | 50.812 | 44.581 | [45.954](specialists/CO/README.md) |
| [CR](new/CR/README.md) | 32 | 6019 | 8.547 | 290.022 | 48.636 | 44.554 | [41.170](specialists/CR/README.md) |

## Pass 2 medians in milliseconds

| App | Requests | Bytes | B | S | P | D | X |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| [D](new/D/README.md) | 1 | 244 | 10.102 | 9.077 | 39.262 | 39.093 | [42.462](specialists/D/README.md) |
| [G](new/G/README.md) | 1 | 103 | 8.655 | 7.815 | 38.094 | 38.569 | [41.660](specialists/G/README.md) |
| [R](new/R/README.md) | 1 | 236 | 9.062 | 8.866 | 37.951 | 39.280 | [38.730](specialists/R/README.md) |
| [V](new/V/README.md) | 1 | 409 | 9.590 | 9.001 | 45.666 | 43.642 | [41.877](specialists/V/README.md) |
| [AA](new/AA/README.md) | 1 | 356 | 10.330 | 10.999 | 45.784 | 42.034 | [44.225](specialists/AA/README.md) |
| [AE](new/AE/README.md) | 1 | 188 | 11.392 | 12.052 | 45.096 | 52.922 | [40.229](specialists/AE/README.md) |
| [AM](new/AM/README.md) | 1 | 236 | 10.162 | 9.119 | 44.880 | 45.597 | [42.453](specialists/AM/README.md) |
| [AN](new/AN/README.md) | 1 | 228 | 11.658 | 10.945 | 42.237 | 42.186 | [41.746](specialists/AN/README.md) |
| [AS](new/AS/README.md) | 1 | 132 | 8.852 | 9.602 | 47.989 | 44.542 | [47.068](specialists/AS/README.md) |
| [AY](new/AY/README.md) | 1 | 113 | 11.107 | 11.668 | 45.002 | 43.715 | [43.086](specialists/AY/README.md) |
| [BD](new/BD/README.md) | 1 | 248 | 12.515 | 11.189 | 42.812 | 35.950 | [37.605](specialists/BD/README.md) |
| [BH](new/BH/README.md) | 1 | 226 | 8.433 | 9.643 | 39.253 | 39.659 | [38.798](specialists/BH/README.md) |
| [BJ](new/BJ/README.md) | 1 | 62 | 9.684 | 8.679 | 40.768 | 41.057 | [41.475](specialists/BJ/README.md) |
| [BO](new/BO/README.md) | 1 | 45 | 9.094 | 11.491 | 46.804 | 51.060 | [43.555](specialists/BO/README.md) |
| [BP](new/BP/README.md) | 1 | 69 | 8.860 | 9.896 | 40.576 | 43.139 | [43.707](specialists/BP/README.md) |
| [BQ](new/BQ/README.md) | 1 | 247 | 12.681 | 11.840 | 38.759 | 38.616 | [40.644](specialists/BQ/README.md) |
| [BT](new/BT/README.md) | 1 | 173 | 8.999 | 8.928 | 43.193 | 43.508 | [45.532](specialists/BT/README.md) |
| [BU](new/BU/README.md) | 1 | 165 | 9.608 | 10.243 | 46.516 | 43.611 | [43.489](specialists/BU/README.md) |
| [BW](new/BW/README.md) | 1 | 325 | 9.155 | 9.674 | 44.603 | 43.284 | [42.054](specialists/BW/README.md) |
| [BY](new/BY/README.md) | 1 | 146 | 10.936 | 11.227 | 53.635 | 47.342 | [53.798](specialists/BY/README.md) |
| [CI](new/CI/README.md) | 1 | 103 | 9.583 | 11.721 | 42.641 | 41.504 | [43.289](specialists/CI/README.md) |
| [CJ](new/CJ/README.md) | 1 | 411 | 10.351 | 14.721 | 54.043 | 45.556 | [42.942](specialists/CJ/README.md) |
| [CO](new/CO/README.md) | 1 | 348 | 9.648 | 9.040 | 41.691 | 45.708 | [41.326](specialists/CO/README.md) |
| [CR](new/CR/README.md) | 1 | 112 | 11.169 | 12.564 | 47.525 | 43.596 | [43.809](specialists/CR/README.md) |
| [D](new/D/README.md) | 8 | 1811 | 8.798 | 72.344 | 45.567 | 42.684 | [42.425](specialists/D/README.md) |
| [G](new/G/README.md) | 8 | 1942 | 10.891 | 74.442 | 51.190 | 44.242 | [42.610](specialists/G/README.md) |
| [R](new/R/README.md) | 8 | 1824 | 8.319 | 67.213 | 44.732 | 40.544 | [38.632](specialists/R/README.md) |
| [V](new/V/README.md) | 8 | 1886 | 8.941 | 82.381 | 47.625 | 44.051 | [41.681](specialists/V/README.md) |
| [AA](new/AA/README.md) | 8 | 1737 | 9.905 | 72.460 | 44.263 | 39.986 | [41.620](specialists/AA/README.md) |
| [AE](new/AE/README.md) | 8 | 2172 | 10.970 | 81.169 | 47.821 | 44.219 | [43.395](specialists/AE/README.md) |
| [AM](new/AM/README.md) | 8 | 1628 | 10.534 | 81.147 | 47.839 | 42.513 | [41.684](specialists/AM/README.md) |
| [AN](new/AN/README.md) | 8 | 1610 | 12.773 | 76.771 | 47.904 | 47.698 | [41.828](specialists/AN/README.md) |
| [AS](new/AS/README.md) | 8 | 1758 | 8.476 | 68.165 | 42.347 | 39.310 | [39.171](specialists/AS/README.md) |
| [AY](new/AY/README.md) | 8 | 1530 | 10.199 | 80.927 | 48.391 | 49.660 | [55.693](specialists/AY/README.md) |
| [BD](new/BD/README.md) | 8 | 1717 | 9.267 | 68.817 | 44.752 | 38.658 | [39.601](specialists/BD/README.md) |
| [BH](new/BH/README.md) | 8 | 1429 | 8.812 | 71.087 | 43.054 | 40.380 | [40.752](specialists/BH/README.md) |
| [BJ](new/BJ/README.md) | 8 | 1453 | 11.029 | 75.279 | 46.656 | 44.077 | [42.454](specialists/BJ/README.md) |
| [BO](new/BO/README.md) | 8 | 2006 | 9.986 | 67.824 | 42.916 | 41.020 | [38.437](specialists/BO/README.md) |
| [BP](new/BP/README.md) | 8 | 2458 | 11.048 | 96.176 | 47.653 | 44.646 | [44.669](specialists/BP/README.md) |
| [BQ](new/BQ/README.md) | 8 | 1538 | 9.754 | 83.080 | 48.532 | 46.264 | [43.120](specialists/BQ/README.md) |
| [BT](new/BT/README.md) | 8 | 1638 | 13.898 | 86.404 | 52.667 | 47.571 | [45.172](specialists/BT/README.md) |
| [BU](new/BU/README.md) | 8 | 1391 | 10.389 | 80.138 | 49.839 | 42.441 | [41.133](specialists/BU/README.md) |
| [BW](new/BW/README.md) | 8 | 1563 | 10.435 | 75.823 | 55.544 | 43.382 | [45.799](specialists/BW/README.md) |
| [BY](new/BY/README.md) | 8 | 2381 | 11.013 | 76.760 | 48.227 | 42.793 | [42.472](specialists/BY/README.md) |
| [CI](new/CI/README.md) | 8 | 1971 | 8.655 | 68.451 | 44.673 | 41.959 | [41.008](specialists/CI/README.md) |
| [CJ](new/CJ/README.md) | 8 | 1644 | 9.109 | 77.595 | 42.859 | 39.742 | [42.197](specialists/CJ/README.md) |
| [CO](new/CO/README.md) | 8 | 2035 | 9.468 | 74.418 | 42.605 | 38.145 | [38.878](specialists/CO/README.md) |
| [CR](new/CR/README.md) | 8 | 1609 | 11.354 | 72.309 | 44.827 | 40.284 | [44.701](specialists/CR/README.md) |
| [D](new/D/README.md) | 32 | 7175 | 10.732 | 334.792 | 50.605 | 46.255 | [42.506](specialists/D/README.md) |
| [G](new/G/README.md) | 32 | 8463 | 9.195 | 292.503 | 43.610 | 47.886 | [39.904](specialists/G/README.md) |
| [R](new/R/README.md) | 32 | 6661 | 8.419 | 281.801 | 43.227 | 39.994 | [39.841](specialists/R/README.md) |
| [V](new/V/README.md) | 32 | 8063 | 13.485 | 298.836 | 48.387 | 43.822 | [41.278](specialists/V/README.md) |
| [AA](new/AA/README.md) | 32 | 7407 | 8.951 | 295.791 | 45.846 | 45.248 | [38.062](specialists/AA/README.md) |
| [AE](new/AE/README.md) | 32 | 7520 | 9.971 | 313.145 | 44.186 | 39.750 | [38.769](specialists/AE/README.md) |
| [AM](new/AM/README.md) | 32 | 7285 | 12.875 | 343.204 | 49.943 | 53.044 | [45.552](specialists/AM/README.md) |
| [AN](new/AN/README.md) | 32 | 6137 | 9.007 | 359.052 | 49.283 | 44.067 | [43.637](specialists/AN/README.md) |
| [AS](new/AS/README.md) | 32 | 7308 | 8.723 | 289.764 | 44.820 | 38.912 | [43.181](specialists/AS/README.md) |
| [AY](new/AY/README.md) | 32 | 6448 | 9.074 | 266.286 | 45.528 | 40.231 | [37.137](specialists/AY/README.md) |
| [BD](new/BD/README.md) | 32 | 6485 | 9.021 | 271.952 | 42.184 | 37.697 | [36.413](specialists/BD/README.md) |
| [BH](new/BH/README.md) | 32 | 6461 | 8.913 | 280.669 | 43.047 | 38.913 | [40.637](specialists/BH/README.md) |
| [BJ](new/BJ/README.md) | 32 | 6278 | 10.622 | 311.809 | 45.922 | 47.965 | [42.183](specialists/BJ/README.md) |
| [BO](new/BO/README.md) | 32 | 7627 | 9.183 | 313.025 | 53.627 | 41.045 | [48.507](specialists/BO/README.md) |
| [BP](new/BP/README.md) | 32 | 8509 | 9.413 | 306.395 | 46.404 | 40.982 | [43.457](specialists/BP/README.md) |
| [BQ](new/BQ/README.md) | 32 | 7567 | 9.152 | 313.655 | 51.057 | 44.820 | [45.510](specialists/BQ/README.md) |
| [BT](new/BT/README.md) | 32 | 6549 | 9.902 | 296.322 | 44.634 | 39.186 | [38.418](specialists/BT/README.md) |
| [BU](new/BU/README.md) | 32 | 5734 | 13.720 | 362.473 | 46.364 | 42.445 | [42.695](specialists/BU/README.md) |
| [BW](new/BW/README.md) | 32 | 6466 | 8.873 | 312.203 | 49.643 | 48.311 | [45.210](specialists/BW/README.md) |
| [BY](new/BY/README.md) | 32 | 8373 | 9.691 | 298.978 | 43.810 | 44.897 | [40.306](specialists/BY/README.md) |
| [CI](new/CI/README.md) | 32 | 7425 | 10.664 | 349.989 | 51.997 | 44.696 | [71.385](specialists/CI/README.md) |
| [CJ](new/CJ/README.md) | 32 | 8721 | 10.404 | 284.234 | 50.246 | 44.833 | [45.412](specialists/CJ/README.md) |
| [CO](new/CO/README.md) | 32 | 7066 | 10.233 | 295.099 | 48.667 | 40.352 | [41.676](specialists/CO/README.md) |
| [CR](new/CR/README.md) | 32 | 6019 | 10.126 | 305.716 | 45.031 | 43.128 | [40.506](specialists/CR/README.md) |
