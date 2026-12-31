# Repeated arithmetic from launch to exit

[Plan](DESIGN.md) · [Selection](SCREEN.md) · [Verification](audit.py) · [Pass one](measurements/commands-1.jsonl) · [Pass two](measurements/commands-2.jsonl) · [Cross-checks](measurements/declines.jsonl)

On 96 reserved jobs the installed Python solver took 4.353× and 3.882× the time of the selected Go command in total. The command finished sooner on 96 and 96 jobs. On the short tests the direct Python loop took 4.779× and 4.110× as long. On the large tests the direct loop took 17.010× and 14.960× as long.

A first tries CO and falls back to AS. The general Go control B uses AS and took 0.998× and 1.022× as long on the full reserved group. X is a different compiled shortcut written for each familiar example. It shares a test binary with B. P runs the portable [0.25.0 package](https://github.com/hugolikesC/speedups/releases/tag/v0.25.0). D applies a literal Python loop written for the problem. It is omitted at the largest horizon.

Short jobs use twelve individual updates. Middle and large use 200,000 and two million. Long jobs use 10¹⁵ steps. The command checks a JSON array before computing the final state. The number of requested updates gives no measured speed for a loop we did not run.

All 8,160 launches returned the expected result. The passes used CPython 3.13.18 and 3.15.3 on one Apple Silicon Mac with the same native executables. Each job ran in five shuffled blocks. The second pass reversed both orders. Times include launching a new process, loading prepared data, computing, capturing output and exiting. Installation, builds, preparing the files and result checks are outside the timer. The operating system may cache files. Cross-language comparisons include interpreter startup and other implementation differences.

On 19 of the 192 inputs the first method declined during the independent check. The timed release command pays for both attempts whenever this happens.

## Ratios by size

A ratio greater than one favors A. Divide the sum of the rival’s job medians by the sum for A on the same inputs. Low and high give the extreme individual ratios. Each scale has 24 inputs.

| Pass | Set | Steps | Rival | A ms | Rival ms | Ratio | Wins | Ties | Losses | Low | High |
| ---: | --- | ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | Reserved | 12 | P | 225.635 | 1027.909 | 4.556× | 24 | 0 | 0 | 3.351× | 5.869× |
| 1 | Reserved | 12 | D | 225.635 | 1078.357 | 4.779× | 24 | 0 | 0 | 3.686× | 5.997× |
| 1 | Reserved | 12 | B | 225.635 | 221.513 | 0.982× | 11 | 0 | 13 | 0.749× | 1.134× |
| 1 | Reserved | 200,000 | P | 248.754 | 1084.941 | 4.361× | 24 | 0 | 0 | 3.173× | 5.427× |
| 1 | Reserved | 200,000 | D | 248.754 | 1495.388 | 6.012× | 24 | 0 | 0 | 4.130× | 7.939× |
| 1 | Reserved | 200,000 | B | 248.754 | 241.717 | 0.972× | 10 | 0 | 14 | 0.631× | 1.395× |
| 1 | Reserved | 2,000,000 | P | 310.993 | 1239.433 | 3.985× | 24 | 0 | 0 | 3.475× | 5.394× |
| 1 | Reserved | 2,000,000 | D | 310.993 | 5289.971 | 17.010× | 24 | 0 | 0 | 9.006× | 26.791× |
| 1 | Reserved | 2,000,000 | B | 310.993 | 313.430 | 1.008× | 13 | 0 | 11 | 0.678× | 1.455× |
| 1 | Reserved | 10¹⁵ | P | 226.138 | 1050.414 | 4.645× | 24 | 0 | 0 | 3.638× | 5.555× |
| 1 | Reserved | 10¹⁵ | B | 226.138 | 232.419 | 1.028× | 14 | 0 | 10 | 0.829× | 1.282× |
| 1 | Familiar | 12 | P | 221.465 | 1013.243 | 4.575× | 24 | 0 | 0 | 3.347× | 5.618× |
| 1 | Familiar | 12 | D | 221.465 | 1056.282 | 4.770× | 24 | 0 | 0 | 3.482× | 5.828× |
| 1 | Familiar | 12 | B | 221.465 | 226.745 | 1.024× | 13 | 0 | 11 | 0.723× | 1.449× |
| 1 | Familiar | 12 | X | 221.465 | 218.282 | 0.986× | 13 | 0 | 11 | 0.659× | 1.323× |
| 1 | Familiar | 200,000 | P | 247.953 | 1069.522 | 4.313× | 24 | 0 | 0 | 3.227× | 6.276× |
| 1 | Familiar | 200,000 | D | 247.953 | 1572.713 | 6.343× | 24 | 0 | 0 | 4.410× | 12.336× |
| 1 | Familiar | 200,000 | B | 247.953 | 245.432 | 0.990× | 8 | 0 | 16 | 0.769× | 1.672× |
| 1 | Familiar | 200,000 | X | 247.953 | 243.623 | 0.983× | 12 | 0 | 12 | 0.680× | 1.219× |
| 1 | Familiar | 2,000,000 | P | 313.701 | 1226.311 | 3.909× | 24 | 0 | 0 | 2.382× | 6.085× |
| 1 | Familiar | 2,000,000 | D | 313.701 | 5940.290 | 18.936× | 24 | 0 | 0 | 9.518× | 75.910× |
| 1 | Familiar | 2,000,000 | B | 313.701 | 308.998 | 0.985× | 14 | 0 | 10 | 0.372× | 1.761× |
| 1 | Familiar | 2,000,000 | X | 313.701 | 282.190 | 0.900× | 9 | 0 | 15 | 0.533× | 1.387× |
| 1 | Familiar | 10¹⁵ | P | 231.340 | 1046.133 | 4.522× | 24 | 0 | 0 | 3.547× | 5.406× |
| 1 | Familiar | 10¹⁵ | B | 231.340 | 218.266 | 0.943× | 8 | 0 | 16 | 0.699× | 1.197× |
| 1 | Familiar | 10¹⁵ | X | 231.340 | 224.750 | 0.972× | 11 | 0 | 13 | 0.744× | 1.234× |
| 2 | Reserved | 12 | P | 247.984 | 1006.519 | 4.059× | 24 | 0 | 0 | 3.071× | 6.022× |
| 2 | Reserved | 12 | D | 247.984 | 1019.144 | 4.110× | 24 | 0 | 0 | 3.172× | 5.814× |
| 2 | Reserved | 12 | B | 247.984 | 241.608 | 0.974× | 9 | 0 | 15 | 0.719× | 1.240× |
| 2 | Reserved | 200,000 | P | 269.113 | 1025.717 | 3.811× | 24 | 0 | 0 | 2.810× | 4.892× |
| 2 | Reserved | 200,000 | D | 269.113 | 1407.690 | 5.231× | 24 | 0 | 0 | 3.916× | 6.414× |
| 2 | Reserved | 200,000 | B | 269.113 | 272.212 | 1.012× | 14 | 0 | 10 | 0.688× | 1.285× |
| 2 | Reserved | 2,000,000 | P | 310.438 | 1103.826 | 3.556× | 24 | 0 | 0 | 2.702× | 5.308× |
| 2 | Reserved | 2,000,000 | D | 310.438 | 4644.100 | 14.960× | 24 | 0 | 0 | 7.943× | 26.929× |
| 2 | Reserved | 2,000,000 | B | 310.438 | 333.064 | 1.073× | 15 | 0 | 9 | 0.702× | 2.365× |
| 2 | Reserved | 10¹⁵ | P | 239.725 | 1006.715 | 4.199× | 24 | 0 | 0 | 3.342× | 5.254× |
| 2 | Reserved | 10¹⁵ | B | 239.725 | 243.589 | 1.016× | 10 | 0 | 14 | 0.832× | 1.510× |
| 2 | Familiar | 12 | P | 237.640 | 981.144 | 4.129× | 24 | 0 | 0 | 3.013× | 5.071× |
| 2 | Familiar | 12 | D | 237.640 | 1026.453 | 4.319× | 24 | 0 | 0 | 3.421× | 5.680× |
| 2 | Familiar | 12 | B | 237.640 | 237.980 | 1.001× | 12 | 0 | 12 | 0.798× | 1.318× |
| 2 | Familiar | 12 | X | 237.640 | 238.376 | 1.003× | 9 | 0 | 15 | 0.797× | 1.352× |
| 2 | Familiar | 200,000 | P | 262.540 | 1027.840 | 3.915× | 24 | 0 | 0 | 2.959× | 5.435× |
| 2 | Familiar | 200,000 | D | 262.540 | 1436.678 | 5.472× | 24 | 0 | 0 | 4.112× | 7.609× |
| 2 | Familiar | 200,000 | B | 262.540 | 274.547 | 1.046× | 13 | 0 | 11 | 0.773× | 1.762× |
| 2 | Familiar | 200,000 | X | 262.540 | 267.794 | 1.020× | 13 | 0 | 11 | 0.802× | 1.321× |
| 2 | Familiar | 2,000,000 | P | 297.643 | 1109.272 | 3.727× | 24 | 0 | 0 | 3.170× | 6.039× |
| 2 | Familiar | 2,000,000 | D | 297.643 | 5426.732 | 18.232× | 24 | 0 | 0 | 7.540× | 74.154× |
| 2 | Familiar | 2,000,000 | B | 297.643 | 325.727 | 1.094× | 14 | 0 | 10 | 0.732× | 1.844× |
| 2 | Familiar | 2,000,000 | X | 297.643 | 320.843 | 1.078× | 13 | 0 | 11 | 0.656× | 2.249× |
| 2 | Familiar | 10¹⁵ | P | 235.125 | 995.595 | 4.234× | 24 | 0 | 0 | 3.355× | 5.349× |
| 2 | Familiar | 10¹⁵ | B | 235.125 | 235.007 | 0.999× | 9 | 0 | 15 | 0.719× | 1.324× |
| 2 | Familiar | 10¹⁵ | X | 235.125 | 243.965 | 1.038× | 14 | 0 | 10 | 0.703× | 1.533× |

## Twofold target

Require a ratio of at least two and no loss greater than 10% on either pass. The same rule applies to each rival.

| Set | Steps | P | D | B | X |
| --- | ---: | --- | --- | --- | --- |
| Reserved | 12 | Yes | Yes | No | — |
| Reserved | 200,000 | Yes | Yes | No | — |
| Reserved | 2,000,000 | Yes | Yes | No | — |
| Reserved | 10¹⁵ | Yes | — | No | — |
| Familiar | 12 | Yes | Yes | No | No |
| Familiar | 200,000 | Yes | Yes | No | No |
| Familiar | 2,000,000 | Yes | Yes | No | No |
| Familiar | 10¹⁵ | Yes | — | No | No |

## Executable fingerprints

* A used SHA-256 `7da7add9af8fa54a827e90749fc0fdd970f7bc15e1778b4cf675795a06ec35f1`.
* B and X used SHA-256 `d3913b6840c97be448b08ebea24091c075b6dd7f2d797450282676ff1f675113`.

## Pass 1 medians in milliseconds

| Set | Task | Steps | Fields | Period | A | P | D | B | X |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Reserved | [D](new/D/README.md) | 12 | 5 | 4 | 9.674 | 44.184 | 46.040 | 8.892 | — |
| Reserved | [G](new/G/README.md) | 12 | 4 | 4 | 11.796 | 39.525 | 43.673 | 9.677 | — |
| Reserved | [R](new/R/README.md) | 12 | 4 | 3 | 8.236 | 41.310 | 45.916 | 8.417 | — |
| Reserved | [V](new/V/README.md) | 12 | 4 | 3 | 8.376 | 39.666 | 43.858 | 9.440 | — |
| Reserved | [AA](new/AA/README.md) | 12 | 4 | 4 | 10.581 | 43.208 | 43.297 | 9.327 | — |
| Reserved | [AE](new/AE/README.md) | 12 | 7 | 4 | 8.941 | 45.753 | 46.985 | 10.143 | — |
| Reserved | [AM](new/AM/README.md) | 12 | 4 | 3 | 8.482 | 42.593 | 49.075 | 9.571 | — |
| Reserved | [AN](new/AN/README.md) | 12 | 5 | 4 | 9.462 | 42.963 | 42.726 | 8.944 | — |
| Reserved | [AS](new/AS/README.md) | 12 | 4 | 3 | 7.606 | 44.640 | 45.615 | 8.479 | — |
| Reserved | [AY](new/AY/README.md) | 12 | 5 | 7 | 10.670 | 43.205 | 47.352 | 9.879 | — |
| Reserved | [BD](new/BD/README.md) | 12 | 5 | 6 | 10.437 | 45.528 | 45.588 | 10.255 | — |
| Reserved | [BH](new/BH/README.md) | 12 | 3 | 3 | 12.531 | 43.572 | 46.191 | 11.526 | — |
| Reserved | [BJ](new/BJ/README.md) | 12 | 3 | 5 | 8.021 | 42.659 | 44.472 | 8.692 | — |
| Reserved | [BO](new/BO/README.md) | 12 | 4 | 10 | 8.539 | 41.771 | 40.846 | 9.185 | — |
| Reserved | [BP](new/BP/README.md) | 12 | 6 | 5 | 9.172 | 45.728 | 46.631 | 8.587 | — |
| Reserved | [BQ](new/BQ/README.md) | 12 | 4 | 3 | 8.315 | 40.014 | 42.166 | 9.279 | — |
| Reserved | [BT](new/BT/README.md) | 12 | 7 | 5 | 9.562 | 48.057 | 42.496 | 9.574 | — |
| Reserved | [BU](new/BU/README.md) | 12 | 6 | 5 | 10.241 | 45.526 | 45.354 | 10.471 | — |
| Reserved | [BW](new/BW/README.md) | 12 | 5 | 8 | 9.460 | 42.380 | 48.651 | 8.494 | — |
| Reserved | [BY](new/BY/README.md) | 12 | 6 | 2 | 8.175 | 41.496 | 45.002 | 8.165 | — |
| Reserved | [CI](new/CI/README.md) | 12 | 5 | 4 | 7.778 | 36.619 | 41.350 | 7.609 | — |
| Reserved | [CJ](new/CJ/README.md) | 12 | 6 | 5 | 8.850 | 47.401 | 47.418 | 8.609 | — |
| Reserved | [CO](new/CO/README.md) | 12 | 3 | 4 | 10.075 | 42.691 | 47.733 | 10.321 | — |
| Reserved | [CR](new/CR/README.md) | 12 | 5 | 4 | 10.655 | 37.422 | 39.920 | 7.976 | — |
| Reserved | [D](new/D/README.md) | 200,000 | 5 | 4 | 9.843 | 43.221 | 51.226 | 9.315 | — |
| Reserved | [G](new/G/README.md) | 200,000 | 4 | 4 | 9.831 | 41.421 | 60.240 | 9.699 | — |
| Reserved | [R](new/R/README.md) | 200,000 | 4 | 3 | 14.959 | 47.460 | 63.977 | 12.683 | — |
| Reserved | [V](new/V/README.md) | 200,000 | 4 | 3 | 10.886 | 47.902 | 77.976 | 11.610 | — |
| Reserved | [AA](new/AA/README.md) | 200,000 | 4 | 4 | 9.370 | 45.534 | 70.694 | 10.440 | — |
| Reserved | [AE](new/AE/README.md) | 200,000 | 7 | 4 | 11.275 | 49.181 | 80.327 | 10.532 | — |
| Reserved | [AM](new/AM/README.md) | 200,000 | 4 | 3 | 11.926 | 48.082 | 60.578 | 11.220 | — |
| Reserved | [AN](new/AN/README.md) | 200,000 | 5 | 4 | 9.923 | 50.040 | 56.271 | 11.121 | — |
| Reserved | [AS](new/AS/README.md) | 200,000 | 4 | 3 | 13.090 | 49.488 | 54.062 | 8.266 | — |
| Reserved | [AY](new/AY/README.md) | 200,000 | 5 | 7 | 9.830 | 41.807 | 63.574 | 9.434 | — |
| Reserved | [BD](new/BD/README.md) | 200,000 | 5 | 6 | 8.451 | 42.099 | 67.096 | 11.786 | — |
| Reserved | [BH](new/BH/README.md) | 200,000 | 3 | 3 | 9.064 | 43.591 | 62.663 | 9.529 | — |
| Reserved | [BJ](new/BJ/README.md) | 200,000 | 3 | 5 | 8.978 | 42.639 | 57.296 | 9.063 | — |
| Reserved | [BO](new/BO/README.md) | 200,000 | 4 | 10 | 10.151 | 43.876 | 58.169 | 9.692 | — |
| Reserved | [BP](new/BP/README.md) | 200,000 | 6 | 5 | 7.888 | 42.304 | 55.987 | 8.791 | — |
| Reserved | [BQ](new/BQ/README.md) | 200,000 | 4 | 3 | 12.302 | 46.123 | 60.038 | 9.670 | — |
| Reserved | [BT](new/BT/README.md) | 200,000 | 7 | 5 | 11.139 | 43.698 | 59.522 | 10.574 | — |
| Reserved | [BU](new/BU/README.md) | 200,000 | 6 | 5 | 13.035 | 46.450 | 68.525 | 11.645 | — |
| Reserved | [BW](new/BW/README.md) | 200,000 | 5 | 8 | 8.492 | 46.083 | 61.429 | 10.087 | — |
| Reserved | [BY](new/BY/README.md) | 200,000 | 6 | 2 | 9.794 | 41.664 | 54.523 | 8.745 | — |
| Reserved | [CI](new/CI/README.md) | 200,000 | 5 | 4 | 9.267 | 48.006 | 62.864 | 8.853 | — |
| Reserved | [CJ](new/CJ/README.md) | 200,000 | 6 | 5 | 12.050 | 47.578 | 62.303 | 11.115 | — |
| Reserved | [CO](new/CO/README.md) | 200,000 | 3 | 4 | 8.543 | 41.491 | 61.763 | 9.148 | — |
| Reserved | [CR](new/CR/README.md) | 200,000 | 5 | 4 | 8.667 | 45.202 | 64.286 | 8.699 | — |
| Reserved | [D](new/D/README.md) | 2,000,000 | 5 | 4 | 11.003 | 51.343 | 125.636 | 12.826 | — |
| Reserved | [G](new/G/README.md) | 2,000,000 | 4 | 4 | 16.635 | 60.850 | 200.117 | 11.278 | — |
| Reserved | [R](new/R/README.md) | 2,000,000 | 4 | 3 | 12.202 | 54.921 | 182.935 | 12.177 | — |
| Reserved | [V](new/V/README.md) | 2,000,000 | 4 | 3 | 14.239 | 49.486 | 371.900 | 14.869 | — |
| Reserved | [AA](new/AA/README.md) | 2,000,000 | 4 | 4 | 12.126 | 49.269 | 324.881 | 11.624 | — |
| Reserved | [AE](new/AE/README.md) | 2,000,000 | 7 | 4 | 13.852 | 49.346 | 343.827 | 15.050 | — |
| Reserved | [AM](new/AM/README.md) | 2,000,000 | 4 | 3 | 11.597 | 59.755 | 162.411 | 14.030 | — |
| Reserved | [AN](new/AN/README.md) | 2,000,000 | 5 | 4 | 13.353 | 46.970 | 197.948 | 12.371 | — |
| Reserved | [AS](new/AS/README.md) | 2,000,000 | 4 | 3 | 13.818 | 49.551 | 124.440 | 12.053 | — |
| Reserved | [AY](new/AY/README.md) | 2,000,000 | 5 | 7 | 12.337 | 45.343 | 226.440 | 17.945 | — |
| Reserved | [BD](new/BD/README.md) | 2,000,000 | 5 | 6 | 11.702 | 49.634 | 271.951 | 12.700 | — |
| Reserved | [BH](new/BH/README.md) | 2,000,000 | 3 | 3 | 12.723 | 47.684 | 255.663 | 11.014 | — |
| Reserved | [BJ](new/BJ/README.md) | 2,000,000 | 3 | 5 | 13.978 | 49.871 | 178.967 | 13.995 | — |
| Reserved | [BO](new/BO/README.md) | 2,000,000 | 4 | 10 | 12.285 | 51.671 | 171.611 | 12.725 | — |
| Reserved | [BP](new/BP/README.md) | 2,000,000 | 6 | 5 | 12.266 | 45.852 | 205.991 | 11.366 | — |
| Reserved | [BQ](new/BQ/README.md) | 2,000,000 | 4 | 3 | 14.916 | 54.124 | 246.859 | 11.137 | — |
| Reserved | [BT](new/BT/README.md) | 2,000,000 | 7 | 5 | 12.193 | 59.298 | 177.367 | 12.510 | — |
| Reserved | [BU](new/BU/README.md) | 2,000,000 | 6 | 5 | 13.598 | 51.975 | 251.548 | 14.698 | — |
| Reserved | [BW](new/BW/README.md) | 2,000,000 | 5 | 8 | 9.157 | 49.392 | 164.602 | 12.057 | — |
| Reserved | [BY](new/BY/README.md) | 2,000,000 | 6 | 2 | 12.788 | 59.925 | 182.962 | 12.072 | — |
| Reserved | [CI](new/CI/README.md) | 2,000,000 | 5 | 4 | 13.084 | 50.031 | 252.881 | 11.608 | — |
| Reserved | [CJ](new/CJ/README.md) | 2,000,000 | 6 | 5 | 13.410 | 51.152 | 242.356 | 16.488 | — |
| Reserved | [CO](new/CO/README.md) | 2,000,000 | 3 | 4 | 14.023 | 50.782 | 172.353 | 14.204 | — |
| Reserved | [CR](new/CR/README.md) | 2,000,000 | 5 | 4 | 13.709 | 51.207 | 254.328 | 12.633 | — |
| Reserved | [D](new/D/README.md) | 10¹⁵ | 5 | 4 | 9.457 | 38.876 | — | 8.298 | — |
| Reserved | [G](new/G/README.md) | 10¹⁵ | 4 | 4 | 7.807 | 42.205 | — | 8.526 | — |
| Reserved | [R](new/R/README.md) | 10¹⁵ | 4 | 3 | 7.833 | 42.923 | — | 9.756 | — |
| Reserved | [V](new/V/README.md) | 10¹⁵ | 4 | 3 | 11.217 | 49.529 | — | 14.383 | — |
| Reserved | [AA](new/AA/README.md) | 10¹⁵ | 4 | 4 | 10.059 | 45.343 | — | 9.678 | — |
| Reserved | [AE](new/AE/README.md) | 10¹⁵ | 7 | 4 | 9.712 | 47.552 | — | 8.486 | — |
| Reserved | [AM](new/AM/README.md) | 10¹⁵ | 4 | 3 | 8.271 | 41.516 | — | 9.632 | — |
| Reserved | [AN](new/AN/README.md) | 10¹⁵ | 5 | 4 | 8.786 | 42.718 | — | 9.554 | — |
| Reserved | [AS](new/AS/README.md) | 10¹⁵ | 4 | 3 | 7.795 | 37.681 | — | 8.004 | — |
| Reserved | [AY](new/AY/README.md) | 10¹⁵ | 5 | 7 | 8.281 | 43.056 | — | 9.364 | — |
| Reserved | [BD](new/BD/README.md) | 10¹⁵ | 5 | 6 | 10.612 | 45.675 | — | 9.368 | — |
| Reserved | [BH](new/BH/README.md) | 10¹⁵ | 3 | 3 | 9.268 | 39.795 | — | 7.684 | — |
| Reserved | [BJ](new/BJ/README.md) | 10¹⁵ | 3 | 5 | 10.948 | 44.640 | — | 10.035 | — |
| Reserved | [BO](new/BO/README.md) | 10¹⁵ | 4 | 10 | 12.471 | 46.998 | — | 11.621 | — |
| Reserved | [BP](new/BP/README.md) | 10¹⁵ | 6 | 5 | 9.343 | 43.233 | — | 9.701 | — |
| Reserved | [BQ](new/BQ/README.md) | 10¹⁵ | 4 | 3 | 7.444 | 41.355 | — | 8.011 | — |
| Reserved | [BT](new/BT/README.md) | 10¹⁵ | 7 | 5 | 8.971 | 46.602 | — | 9.275 | — |
| Reserved | [BU](new/BU/README.md) | 10¹⁵ | 6 | 5 | 9.348 | 43.197 | — | 9.591 | — |
| Reserved | [BW](new/BW/README.md) | 10¹⁵ | 5 | 8 | 8.388 | 40.494 | — | 9.334 | — |
| Reserved | [BY](new/BY/README.md) | 10¹⁵ | 6 | 2 | 10.388 | 46.952 | — | 10.105 | — |
| Reserved | [CI](new/CI/README.md) | 10¹⁵ | 5 | 4 | 10.684 | 48.007 | — | 10.647 | — |
| Reserved | [CJ](new/CJ/README.md) | 10¹⁵ | 6 | 5 | 8.137 | 39.262 | — | 10.117 | — |
| Reserved | [CO](new/CO/README.md) | 10¹⁵ | 3 | 4 | 9.094 | 49.786 | — | 10.578 | — |
| Reserved | [CR](new/CR/README.md) | 10¹⁵ | 5 | 4 | 11.824 | 43.020 | — | 10.672 | — |
| Familiar | [D](../periodic/applications/D/README.md) | 12 | 6 | 5 | 8.496 | 38.722 | 43.573 | 9.709 | 8.886 |
| Familiar | [G](../periodic/applications/G/README.md) | 12 | 4 | 4 | 7.665 | 41.609 | 41.493 | 8.233 | 8.855 |
| Familiar | [R](../periodic/applications/R/README.md) | 12 | 6 | 7 | 12.849 | 43.446 | 44.746 | 11.570 | 10.505 |
| Familiar | [V](../periodic/applications/V/README.md) | 12 | 7 | 3 | 7.462 | 37.597 | 38.096 | 7.359 | 7.721 |
| Familiar | [AA](../periodic/applications/AA/README.md) | 12 | 7 | 7 | 8.421 | 40.528 | 41.131 | 9.192 | 8.698 |
| Familiar | [AE](../periodic/applications/AE/README.md) | 12 | 8 | 8 | 9.711 | 39.448 | 40.322 | 8.623 | 8.873 |
| Familiar | [AM](../periodic/applications/AM/README.md) | 12 | 6 | 3 | 8.975 | 44.915 | 47.250 | 9.092 | 11.869 |
| Familiar | [AN](../periodic/applications/AN/README.md) | 12 | 5 | 8 | 12.192 | 40.808 | 45.765 | 8.816 | 8.036 |
| Familiar | [AS](../periodic/applications/AS/README.md) | 12 | 7 | 9 | 10.115 | 43.556 | 46.579 | 9.714 | 9.781 |
| Familiar | [AY](../periodic/applications/AY/README.md) | 12 | 6 | 8 | 9.419 | 42.190 | 45.961 | 8.767 | 9.312 |
| Familiar | [BD](../periodic/applications/BD/README.md) | 12 | 8 | 9 | 8.995 | 40.631 | 42.607 | 10.610 | 9.986 |
| Familiar | [BH](../periodic/applications/BH/README.md) | 12 | 8 | 4 | 8.760 | 42.508 | 46.250 | 10.428 | 9.527 |
| Familiar | [BJ](../periodic/applications/BJ/README.md) | 12 | 6 | 7 | 9.332 | 41.517 | 42.484 | 9.308 | 8.370 |
| Familiar | [BO](../periodic/applications/BO/README.md) | 12 | 6 | 4 | 9.039 | 42.304 | 40.238 | 8.442 | 8.270 |
| Familiar | [BP](../periodic/applications/BP/README.md) | 12 | 7 | 3 | 8.892 | 41.625 | 43.838 | 9.779 | 8.591 |
| Familiar | [BQ](../periodic/applications/BQ/README.md) | 12 | 5 | 5 | 8.649 | 48.589 | 49.905 | 8.301 | 8.744 |
| Familiar | [BT](../periodic/applications/BT/README.md) | 12 | 5 | 10 | 11.013 | 47.048 | 49.644 | 9.999 | 11.514 |
| Familiar | [BU](../periodic/applications/BU/README.md) | 12 | 8 | 7 | 9.425 | 45.495 | 44.228 | 8.265 | 7.968 |
| Familiar | [BW](../periodic/applications/BW/README.md) | 12 | 7 | 6 | 8.563 | 42.096 | 42.786 | 9.120 | 8.713 |
| Familiar | [BY](../periodic/applications/BY/README.md) | 12 | 6 | 3 | 8.896 | 43.598 | 44.212 | 9.201 | 8.789 |
| Familiar | [CI](../periodic/applications/CI/README.md) | 12 | 6 | 5 | 9.298 | 40.669 | 41.573 | 9.729 | 8.394 |
| Familiar | [CJ](../periodic/applications/CJ/README.md) | 12 | 3 | 8 | 8.030 | 37.384 | 41.917 | 11.634 | 9.502 |
| Familiar | [CO](../periodic/applications/CO/README.md) | 12 | 4 | 4 | 8.636 | 46.405 | 50.327 | 12.062 | 8.672 |
| Familiar | [CR](../periodic/applications/CR/README.md) | 12 | 7 | 4 | 8.636 | 40.552 | 41.356 | 8.793 | 8.704 |
| Familiar | [D](../periodic/applications/D/README.md) | 200,000 | 6 | 5 | 11.556 | 37.290 | 58.215 | 9.783 | 7.861 |
| Familiar | [G](../periodic/applications/G/README.md) | 200,000 | 4 | 4 | 8.646 | 50.740 | 78.704 | 13.005 | 9.752 |
| Familiar | [R](../periodic/applications/R/README.md) | 200,000 | 6 | 7 | 12.424 | 43.675 | 54.783 | 10.933 | 10.091 |
| Familiar | [V](../periodic/applications/V/README.md) | 200,000 | 7 | 3 | 8.986 | 42.641 | 91.954 | 12.443 | 9.798 |
| Familiar | [AA](../periodic/applications/AA/README.md) | 200,000 | 7 | 7 | 10.900 | 40.789 | 66.802 | 8.392 | 10.847 |
| Familiar | [AE](../periodic/applications/AE/README.md) | 200,000 | 8 | 8 | 9.857 | 41.001 | 50.798 | 9.683 | 9.612 |
| Familiar | [AM](../periodic/applications/AM/README.md) | 200,000 | 6 | 3 | 10.268 | 42.998 | 55.429 | 8.344 | 9.437 |
| Familiar | [AN](../periodic/applications/AN/README.md) | 200,000 | 5 | 8 | 10.503 | 44.019 | 56.734 | 9.342 | 11.166 |
| Familiar | [AS](../periodic/applications/AS/README.md) | 200,000 | 7 | 9 | 9.268 | 42.117 | 63.305 | 8.555 | 9.823 |
| Familiar | [AY](../periodic/applications/AY/README.md) | 200,000 | 6 | 8 | 9.724 | 41.480 | 59.242 | 8.684 | 8.368 |
| Familiar | [BD](../periodic/applications/BD/README.md) | 200,000 | 8 | 9 | 9.018 | 45.183 | 111.249 | 15.079 | 9.486 |
| Familiar | [BH](../periodic/applications/BH/README.md) | 200,000 | 8 | 4 | 11.578 | 42.452 | 66.422 | 11.402 | 11.441 |
| Familiar | [BJ](../periodic/applications/BJ/README.md) | 200,000 | 6 | 7 | 8.775 | 42.606 | 59.707 | 8.936 | 9.647 |
| Familiar | [BO](../periodic/applications/BO/README.md) | 200,000 | 6 | 4 | 10.489 | 45.711 | 58.425 | 9.711 | 12.781 |
| Familiar | [BP](../periodic/applications/BP/README.md) | 200,000 | 7 | 3 | 10.938 | 44.334 | 66.327 | 8.618 | 8.781 |
| Familiar | [BQ](../periodic/applications/BQ/README.md) | 200,000 | 5 | 5 | 14.919 | 52.097 | 76.621 | 11.476 | 13.235 |
| Familiar | [BT](../periodic/applications/BT/README.md) | 200,000 | 5 | 10 | 8.626 | 47.787 | 59.571 | 8.084 | 8.475 |
| Familiar | [BU](../periodic/applications/BU/README.md) | 200,000 | 8 | 7 | 11.238 | 45.235 | 64.500 | 8.672 | 11.326 |
| Familiar | [BW](../periodic/applications/BW/README.md) | 200,000 | 7 | 6 | 12.197 | 48.905 | 70.614 | 14.349 | 14.641 |
| Familiar | [BY](../periodic/applications/BY/README.md) | 200,000 | 6 | 3 | 9.961 | 42.822 | 61.155 | 9.943 | 10.259 |
| Familiar | [CI](../periodic/applications/CI/README.md) | 200,000 | 6 | 5 | 10.102 | 46.045 | 61.383 | 10.184 | 8.979 |
| Familiar | [CJ](../periodic/applications/CJ/README.md) | 200,000 | 3 | 8 | 9.554 | 43.807 | 56.789 | 9.250 | 10.451 |
| Familiar | [CO](../periodic/applications/CO/README.md) | 200,000 | 4 | 4 | 8.432 | 52.918 | 67.126 | 9.629 | 8.575 |
| Familiar | [CR](../periodic/applications/CR/README.md) | 200,000 | 7 | 4 | 9.993 | 42.867 | 56.858 | 10.935 | 8.792 |
| Familiar | [D](../periodic/applications/D/README.md) | 2,000,000 | 6 | 5 | 13.410 | 50.327 | 165.384 | 13.461 | 12.839 |
| Familiar | [G](../periodic/applications/G/README.md) | 2,000,000 | 4 | 4 | 10.484 | 51.765 | 285.119 | 12.279 | 10.442 |
| Familiar | [R](../periodic/applications/R/README.md) | 2,000,000 | 6 | 7 | 9.568 | 58.223 | 115.232 | 9.573 | 8.689 |
| Familiar | [V](../periodic/applications/V/README.md) | 2,000,000 | 7 | 3 | 11.364 | 49.334 | 462.035 | 16.606 | 10.843 |
| Familiar | [AA](../periodic/applications/AA/README.md) | 2,000,000 | 7 | 7 | 13.246 | 45.258 | 291.371 | 11.450 | 8.759 |
| Familiar | [AE](../periodic/applications/AE/README.md) | 2,000,000 | 8 | 8 | 13.242 | 56.989 | 126.043 | 8.774 | 8.961 |
| Familiar | [AM](../periodic/applications/AM/README.md) | 2,000,000 | 6 | 3 | 11.824 | 52.357 | 137.945 | 13.139 | 12.115 |
| Familiar | [AN](../periodic/applications/AN/README.md) | 2,000,000 | 5 | 8 | 12.080 | 60.725 | 202.492 | 11.044 | 10.900 |
| Familiar | [AS](../periodic/applications/AS/README.md) | 2,000,000 | 7 | 9 | 12.827 | 54.163 | 233.723 | 14.921 | 12.507 |
| Familiar | [AY](../periodic/applications/AY/README.md) | 2,000,000 | 6 | 8 | 13.301 | 49.910 | 207.850 | 21.131 | 9.837 |
| Familiar | [BD](../periodic/applications/BD/README.md) | 2,000,000 | 8 | 9 | 9.740 | 44.303 | 739.393 | 17.157 | 11.121 |
| Familiar | [BH](../periodic/applications/BH/README.md) | 2,000,000 | 8 | 4 | 12.221 | 47.254 | 282.686 | 12.832 | 14.136 |
| Familiar | [BJ](../periodic/applications/BJ/README.md) | 2,000,000 | 6 | 7 | 13.622 | 49.636 | 209.279 | 12.351 | 14.040 |
| Familiar | [BO](../periodic/applications/BO/README.md) | 2,000,000 | 6 | 4 | 10.668 | 49.582 | 186.218 | 12.496 | 14.797 |
| Familiar | [BP](../periodic/applications/BP/README.md) | 2,000,000 | 7 | 3 | 12.286 | 47.986 | 234.947 | 10.200 | 10.678 |
| Familiar | [BQ](../periodic/applications/BQ/README.md) | 2,000,000 | 5 | 5 | 13.701 | 51.054 | 302.415 | 15.146 | 12.921 |
| Familiar | [BT](../periodic/applications/BT/README.md) | 2,000,000 | 5 | 10 | 15.764 | 49.781 | 187.899 | 12.146 | 15.998 |
| Familiar | [BU](../periodic/applications/BU/README.md) | 2,000,000 | 8 | 7 | 21.412 | 51.008 | 269.009 | 11.802 | 11.410 |
| Familiar | [BW](../periodic/applications/BW/README.md) | 2,000,000 | 7 | 6 | 20.895 | 50.829 | 286.884 | 7.770 | 12.337 |
| Familiar | [BY](../periodic/applications/BY/README.md) | 2,000,000 | 6 | 3 | 10.075 | 49.097 | 207.611 | 13.573 | 10.186 |
| Familiar | [CI](../periodic/applications/CI/README.md) | 2,000,000 | 6 | 5 | 12.013 | 51.796 | 227.373 | 12.039 | 12.902 |
| Familiar | [CJ](../periodic/applications/CJ/README.md) | 2,000,000 | 3 | 8 | 11.756 | 49.704 | 162.735 | 11.254 | 9.803 |
| Familiar | [CO](../periodic/applications/CO/README.md) | 2,000,000 | 4 | 4 | 13.661 | 51.354 | 233.908 | 11.801 | 14.895 |
| Familiar | [CR](../periodic/applications/CR/README.md) | 2,000,000 | 7 | 4 | 14.542 | 53.874 | 182.739 | 16.054 | 11.074 |
| Familiar | [D](../periodic/applications/D/README.md) | 10¹⁵ | 6 | 5 | 9.614 | 45.482 | — | 9.082 | 9.706 |
| Familiar | [G](../periodic/applications/G/README.md) | 10¹⁵ | 4 | 4 | 9.886 | 43.173 | — | 8.083 | 10.843 |
| Familiar | [R](../periodic/applications/R/README.md) | 10¹⁵ | 6 | 7 | 10.484 | 45.978 | — | 10.760 | 9.464 |
| Familiar | [V](../periodic/applications/V/README.md) | 10¹⁵ | 7 | 3 | 9.640 | 44.864 | — | 9.689 | 9.794 |
| Familiar | [AA](../periodic/applications/AA/README.md) | 10¹⁵ | 7 | 7 | 9.755 | 46.360 | — | 10.218 | 10.851 |
| Familiar | [AE](../periodic/applications/AE/README.md) | 10¹⁵ | 8 | 8 | 12.133 | 43.030 | — | 8.482 | 11.465 |
| Familiar | [AM](../periodic/applications/AM/README.md) | 10¹⁵ | 6 | 3 | 8.213 | 44.396 | — | 8.025 | 8.520 |
| Familiar | [AN](../periodic/applications/AN/README.md) | 10¹⁵ | 5 | 8 | 11.404 | 46.744 | — | 11.398 | 9.794 |
| Familiar | [AS](../periodic/applications/AS/README.md) | 10¹⁵ | 7 | 9 | 10.393 | 44.759 | — | 9.727 | 9.893 |
| Familiar | [AY](../periodic/applications/AY/README.md) | 10¹⁵ | 6 | 8 | 10.217 | 41.583 | — | 8.277 | 9.469 |
| Familiar | [BD](../periodic/applications/BD/README.md) | 10¹⁵ | 8 | 9 | 8.160 | 43.268 | — | 9.771 | 10.068 |
| Familiar | [BH](../periodic/applications/BH/README.md) | 10¹⁵ | 8 | 4 | 8.383 | 40.492 | — | 8.696 | 8.123 |
| Familiar | [BJ](../periodic/applications/BJ/README.md) | 10¹⁵ | 6 | 7 | 9.433 | 42.539 | — | 9.002 | 9.044 |
| Familiar | [BO](../periodic/applications/BO/README.md) | 10¹⁵ | 6 | 4 | 7.402 | 37.035 | — | 7.970 | 7.798 |
| Familiar | [BP](../periodic/applications/BP/README.md) | 10¹⁵ | 7 | 3 | 9.770 | 43.130 | — | 8.753 | 8.799 |
| Familiar | [BQ](../periodic/applications/BQ/README.md) | 10¹⁵ | 5 | 5 | 9.382 | 45.815 | — | 8.596 | 10.762 |
| Familiar | [BT](../periodic/applications/BT/README.md) | 10¹⁵ | 5 | 10 | 7.511 | 39.869 | — | 7.644 | 7.994 |
| Familiar | [BU](../periodic/applications/BU/README.md) | 10¹⁵ | 8 | 7 | 10.910 | 45.020 | — | 8.161 | 8.206 |
| Familiar | [BW](../periodic/applications/BW/README.md) | 10¹⁵ | 7 | 6 | 8.449 | 43.906 | — | 8.491 | 8.763 |
| Familiar | [BY](../periodic/applications/BY/README.md) | 10¹⁵ | 6 | 3 | 9.834 | 47.015 | — | 9.037 | 8.647 |
| Familiar | [CI](../periodic/applications/CI/README.md) | 10¹⁵ | 6 | 5 | 11.937 | 45.572 | — | 11.112 | 12.253 |
| Familiar | [CJ](../periodic/applications/CJ/README.md) | 10¹⁵ | 3 | 8 | 11.296 | 45.019 | — | 10.997 | 8.406 |
| Familiar | [CO](../periodic/applications/CO/README.md) | 10¹⁵ | 4 | 4 | 9.351 | 42.383 | — | 8.552 | 8.835 |
| Familiar | [CR](../periodic/applications/CR/README.md) | 10¹⁵ | 7 | 4 | 7.781 | 38.702 | — | 7.744 | 7.252 |

## Pass 2 medians in milliseconds

| Set | Task | Steps | Fields | Period | A | P | D | B | X |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Reserved | [D](new/D/README.md) | 12 | 5 | 4 | 11.680 | 43.955 | 43.049 | 13.085 | — |
| Reserved | [G](new/G/README.md) | 12 | 4 | 4 | 10.901 | 41.147 | 44.971 | 8.864 | — |
| Reserved | [R](new/R/README.md) | 12 | 4 | 3 | 9.899 | 42.015 | 43.827 | 8.503 | — |
| Reserved | [V](new/V/README.md) | 12 | 4 | 3 | 11.880 | 41.727 | 41.569 | 10.830 | — |
| Reserved | [AA](new/AA/README.md) | 12 | 4 | 4 | 9.370 | 40.961 | 41.539 | 10.238 | — |
| Reserved | [AE](new/AE/README.md) | 12 | 7 | 4 | 11.662 | 45.175 | 45.805 | 8.385 | — |
| Reserved | [AM](new/AM/README.md) | 12 | 4 | 3 | 10.093 | 41.171 | 43.420 | 11.275 | — |
| Reserved | [AN](new/AN/README.md) | 12 | 5 | 4 | 9.146 | 43.377 | 41.383 | 11.343 | — |
| Reserved | [AS](new/AS/README.md) | 12 | 4 | 3 | 10.682 | 43.122 | 43.074 | 9.394 | — |
| Reserved | [AY](new/AY/README.md) | 12 | 5 | 7 | 11.915 | 42.341 | 46.227 | 11.246 | — |
| Reserved | [BD](new/BD/README.md) | 12 | 5 | 6 | 8.639 | 37.273 | 40.373 | 9.187 | — |
| Reserved | [BH](new/BH/README.md) | 12 | 3 | 3 | 8.616 | 41.528 | 40.382 | 10.541 | — |
| Reserved | [BJ](new/BJ/README.md) | 12 | 3 | 5 | 12.968 | 42.453 | 41.131 | 11.504 | — |
| Reserved | [BO](new/BO/README.md) | 12 | 4 | 10 | 13.388 | 41.120 | 42.829 | 13.492 | — |
| Reserved | [BP](new/BP/README.md) | 12 | 6 | 5 | 8.974 | 39.246 | 43.204 | 8.160 | — |
| Reserved | [BQ](new/BQ/README.md) | 12 | 4 | 3 | 8.497 | 38.227 | 36.644 | 7.841 | — |
| Reserved | [BT](new/BT/README.md) | 12 | 7 | 5 | 11.177 | 49.907 | 45.327 | 10.865 | — |
| Reserved | [BU](new/BU/README.md) | 12 | 6 | 5 | 9.569 | 38.023 | 39.382 | 8.697 | — |
| Reserved | [BW](new/BW/README.md) | 12 | 5 | 8 | 11.224 | 43.855 | 43.048 | 11.200 | — |
| Reserved | [BY](new/BY/README.md) | 12 | 6 | 2 | 9.404 | 41.545 | 46.263 | 10.865 | — |
| Reserved | [CI](new/CI/README.md) | 12 | 5 | 4 | 11.993 | 40.154 | 39.698 | 10.735 | — |
| Reserved | [CJ](new/CJ/README.md) | 12 | 6 | 5 | 9.547 | 40.890 | 40.565 | 7.831 | — |
| Reserved | [CO](new/CO/README.md) | 12 | 3 | 4 | 8.227 | 49.543 | 47.831 | 9.044 | — |
| Reserved | [CR](new/CR/README.md) | 12 | 5 | 4 | 8.531 | 37.762 | 37.603 | 8.483 | — |
| Reserved | [D](new/D/README.md) | 200,000 | 5 | 4 | 9.430 | 42.717 | 49.228 | 12.117 | — |
| Reserved | [G](new/G/README.md) | 200,000 | 4 | 4 | 9.464 | 37.980 | 54.395 | 9.091 | — |
| Reserved | [R](new/R/README.md) | 200,000 | 4 | 3 | 12.864 | 48.902 | 63.310 | 14.812 | — |
| Reserved | [V](new/V/README.md) | 200,000 | 4 | 3 | 12.181 | 51.326 | 73.275 | 10.488 | — |
| Reserved | [AA](new/AA/README.md) | 200,000 | 4 | 4 | 13.028 | 45.364 | 61.368 | 8.965 | — |
| Reserved | [AE](new/AE/README.md) | 200,000 | 7 | 4 | 10.949 | 45.758 | 68.379 | 10.656 | — |
| Reserved | [AM](new/AM/README.md) | 200,000 | 4 | 3 | 13.443 | 42.819 | 60.329 | 13.939 | — |
| Reserved | [AN](new/AN/README.md) | 200,000 | 5 | 4 | 9.145 | 40.062 | 54.737 | 9.824 | — |
| Reserved | [AS](new/AS/README.md) | 200,000 | 4 | 3 | 10.374 | 41.623 | 53.891 | 10.948 | — |
| Reserved | [AY](new/AY/README.md) | 200,000 | 5 | 7 | 13.600 | 49.250 | 64.833 | 13.441 | — |
| Reserved | [BD](new/BD/README.md) | 200,000 | 5 | 6 | 8.665 | 38.701 | 52.245 | 9.577 | — |
| Reserved | [BH](new/BH/README.md) | 200,000 | 3 | 3 | 11.395 | 41.475 | 61.787 | 11.730 | — |
| Reserved | [BJ](new/BJ/README.md) | 200,000 | 3 | 5 | 10.798 | 40.613 | 52.466 | 13.127 | — |
| Reserved | [BO](new/BO/README.md) | 200,000 | 4 | 10 | 10.299 | 38.441 | 53.035 | 10.398 | — |
| Reserved | [BP](new/BP/README.md) | 200,000 | 6 | 5 | 10.171 | 40.480 | 58.122 | 9.937 | — |
| Reserved | [BQ](new/BQ/README.md) | 200,000 | 4 | 3 | 11.443 | 44.128 | 62.155 | 10.898 | — |
| Reserved | [BT](new/BT/README.md) | 200,000 | 7 | 5 | 8.376 | 38.504 | 53.599 | 8.037 | — |
| Reserved | [BU](new/BU/README.md) | 200,000 | 6 | 5 | 12.949 | 41.969 | 57.487 | 13.239 | — |
| Reserved | [BW](new/BW/README.md) | 200,000 | 5 | 8 | 9.755 | 42.279 | 61.096 | 10.141 | — |
| Reserved | [BY](new/BY/README.md) | 200,000 | 6 | 2 | 10.790 | 40.407 | 54.272 | 10.845 | — |
| Reserved | [CI](new/CI/README.md) | 200,000 | 5 | 4 | 13.508 | 44.121 | 63.167 | 12.714 | — |
| Reserved | [CJ](new/CJ/README.md) | 200,000 | 6 | 5 | 12.802 | 45.179 | 61.284 | 14.204 | — |
| Reserved | [CO](new/CO/README.md) | 200,000 | 3 | 4 | 8.198 | 40.108 | 52.585 | 9.501 | — |
| Reserved | [CR](new/CR/README.md) | 200,000 | 5 | 4 | 15.485 | 43.512 | 60.646 | 13.583 | — |
| Reserved | [D](new/D/README.md) | 2,000,000 | 5 | 4 | 14.444 | 41.232 | 114.731 | 13.858 | — |
| Reserved | [G](new/G/README.md) | 2,000,000 | 4 | 4 | 13.860 | 47.791 | 138.530 | 12.653 | — |
| Reserved | [R](new/R/README.md) | 2,000,000 | 4 | 3 | 13.386 | 40.215 | 176.316 | 16.509 | — |
| Reserved | [V](new/V/README.md) | 2,000,000 | 4 | 3 | 13.441 | 48.637 | 361.953 | 12.678 | — |
| Reserved | [AA](new/AA/README.md) | 2,000,000 | 4 | 4 | 9.711 | 41.025 | 257.294 | 13.210 | — |
| Reserved | [AE](new/AE/README.md) | 2,000,000 | 7 | 4 | 14.425 | 44.178 | 290.113 | 14.917 | — |
| Reserved | [AM](new/AM/README.md) | 2,000,000 | 4 | 3 | 14.832 | 46.175 | 157.928 | 16.711 | — |
| Reserved | [AN](new/AN/README.md) | 2,000,000 | 5 | 4 | 12.616 | 49.752 | 178.122 | 12.929 | — |
| Reserved | [AS](new/AS/README.md) | 2,000,000 | 4 | 3 | 14.117 | 46.034 | 133.469 | 14.967 | — |
| Reserved | [AY](new/AY/README.md) | 2,000,000 | 5 | 7 | 13.200 | 55.297 | 199.181 | 11.805 | — |
| Reserved | [BD](new/BD/README.md) | 2,000,000 | 5 | 6 | 18.773 | 50.716 | 194.424 | 13.559 | — |
| Reserved | [BH](new/BH/README.md) | 2,000,000 | 3 | 3 | 10.808 | 43.027 | 252.136 | 12.794 | — |
| Reserved | [BJ](new/BJ/README.md) | 2,000,000 | 3 | 5 | 10.232 | 45.794 | 134.463 | 11.642 | — |
| Reserved | [BO](new/BO/README.md) | 2,000,000 | 4 | 10 | 14.441 | 42.062 | 149.450 | 14.754 | — |
| Reserved | [BP](new/BP/README.md) | 2,000,000 | 6 | 5 | 12.658 | 41.804 | 154.992 | 10.713 | — |
| Reserved | [BQ](new/BQ/README.md) | 2,000,000 | 4 | 3 | 13.700 | 46.582 | 217.140 | 16.073 | — |
| Reserved | [BT](new/BT/README.md) | 2,000,000 | 7 | 5 | 8.928 | 47.384 | 156.884 | 21.116 | — |
| Reserved | [BU](new/BU/README.md) | 2,000,000 | 6 | 5 | 12.968 | 49.356 | 203.823 | 13.677 | — |
| Reserved | [BW](new/BW/README.md) | 2,000,000 | 5 | 8 | 12.952 | 41.848 | 146.751 | 19.258 | — |
| Reserved | [BY](new/BY/README.md) | 2,000,000 | 6 | 2 | 8.415 | 40.297 | 143.405 | 13.746 | — |
| Reserved | [CI](new/CI/README.md) | 2,000,000 | 5 | 4 | 10.641 | 42.396 | 273.155 | 8.554 | — |
| Reserved | [CJ](new/CJ/README.md) | 2,000,000 | 6 | 5 | 13.273 | 54.802 | 199.696 | 12.695 | — |
| Reserved | [CO](new/CO/README.md) | 2,000,000 | 3 | 4 | 14.931 | 48.698 | 185.618 | 10.475 | — |
| Reserved | [CR](new/CR/README.md) | 2,000,000 | 5 | 4 | 13.685 | 48.722 | 224.528 | 13.769 | — |
| Reserved | [D](new/D/README.md) | 10¹⁵ | 5 | 4 | 8.717 | 42.205 | — | 9.441 | — |
| Reserved | [G](new/G/README.md) | 10¹⁵ | 4 | 4 | 9.261 | 44.205 | — | 11.572 | — |
| Reserved | [R](new/R/README.md) | 10¹⁵ | 4 | 3 | 11.243 | 44.078 | — | 9.408 | — |
| Reserved | [V](new/V/README.md) | 10¹⁵ | 4 | 3 | 13.662 | 45.658 | — | 12.151 | — |
| Reserved | [AA](new/AA/README.md) | 10¹⁵ | 4 | 4 | 8.562 | 36.843 | — | 8.224 | — |
| Reserved | [AE](new/AE/README.md) | 10¹⁵ | 7 | 4 | 9.880 | 38.874 | — | 9.877 | — |
| Reserved | [AM](new/AM/README.md) | 10¹⁵ | 4 | 3 | 9.902 | 43.421 | — | 9.744 | — |
| Reserved | [AN](new/AN/README.md) | 10¹⁵ | 5 | 4 | 7.882 | 41.412 | — | 11.898 | — |
| Reserved | [AS](new/AS/README.md) | 10¹⁵ | 4 | 3 | 11.315 | 45.326 | — | 11.959 | — |
| Reserved | [AY](new/AY/README.md) | 10¹⁵ | 5 | 7 | 12.534 | 42.194 | — | 12.870 | — |
| Reserved | [BD](new/BD/README.md) | 10¹⁵ | 5 | 6 | 9.951 | 46.714 | — | 9.768 | — |
| Reserved | [BH](new/BH/README.md) | 10¹⁵ | 3 | 3 | 10.165 | 41.704 | — | 9.309 | — |
| Reserved | [BJ](new/BJ/README.md) | 10¹⁵ | 3 | 5 | 8.751 | 39.571 | — | 10.478 | — |
| Reserved | [BO](new/BO/README.md) | 10¹⁵ | 4 | 10 | 9.869 | 45.135 | — | 10.256 | — |
| Reserved | [BP](new/BP/README.md) | 10¹⁵ | 6 | 5 | 9.465 | 41.584 | — | 10.356 | — |
| Reserved | [BQ](new/BQ/README.md) | 10¹⁵ | 4 | 3 | 10.977 | 44.786 | — | 10.859 | — |
| Reserved | [BT](new/BT/README.md) | 10¹⁵ | 7 | 5 | 10.098 | 41.438 | — | 9.988 | — |
| Reserved | [BU](new/BU/README.md) | 10¹⁵ | 6 | 5 | 8.434 | 37.514 | — | 9.665 | — |
| Reserved | [BW](new/BW/README.md) | 10¹⁵ | 5 | 8 | 9.799 | 39.988 | — | 8.861 | — |
| Reserved | [BY](new/BY/README.md) | 10¹⁵ | 6 | 2 | 9.625 | 42.473 | — | 9.270 | — |
| Reserved | [CI](new/CI/README.md) | 10¹⁵ | 5 | 4 | 10.093 | 41.869 | — | 9.313 | — |
| Reserved | [CJ](new/CJ/README.md) | 10¹⁵ | 6 | 5 | 10.754 | 38.756 | — | 8.950 | — |
| Reserved | [CO](new/CO/README.md) | 10¹⁵ | 3 | 4 | 8.236 | 40.527 | — | 7.962 | — |
| Reserved | [CR](new/CR/README.md) | 10¹⁵ | 5 | 4 | 10.552 | 40.439 | — | 11.409 | — |
| Familiar | [D](../periodic/applications/D/README.md) | 12 | 6 | 5 | 10.173 | 41.333 | 46.707 | 10.628 | 9.750 |
| Familiar | [G](../periodic/applications/G/README.md) | 12 | 4 | 4 | 9.324 | 42.444 | 45.677 | 9.777 | 8.810 |
| Familiar | [R](../periodic/applications/R/README.md) | 12 | 6 | 7 | 11.052 | 41.673 | 42.830 | 13.229 | 13.102 |
| Familiar | [V](../periodic/applications/V/README.md) | 12 | 7 | 3 | 8.800 | 37.903 | 37.689 | 8.644 | 8.101 |
| Familiar | [AA](../periodic/applications/AA/README.md) | 12 | 7 | 7 | 11.046 | 42.523 | 42.919 | 10.069 | 10.898 |
| Familiar | [AE](../periodic/applications/AE/README.md) | 12 | 8 | 8 | 8.219 | 40.743 | 46.687 | 9.411 | 11.109 |
| Familiar | [AM](../periodic/applications/AM/README.md) | 12 | 6 | 3 | 9.845 | 37.049 | 41.445 | 9.168 | 8.512 |
| Familiar | [AN](../periodic/applications/AN/README.md) | 12 | 5 | 8 | 11.972 | 41.258 | 45.501 | 9.717 | 12.156 |
| Familiar | [AS](../periodic/applications/AS/README.md) | 12 | 7 | 9 | 10.215 | 41.498 | 42.243 | 9.373 | 8.376 |
| Familiar | [AY](../periodic/applications/AY/README.md) | 12 | 6 | 8 | 8.479 | 37.609 | 42.045 | 9.185 | 9.055 |
| Familiar | [BD](../periodic/applications/BD/README.md) | 12 | 8 | 9 | 11.210 | 41.020 | 43.938 | 10.085 | 11.787 |
| Familiar | [BH](../periodic/applications/BH/README.md) | 12 | 8 | 4 | 9.259 | 42.391 | 41.636 | 12.201 | 10.621 |
| Familiar | [BJ](../periodic/applications/BJ/README.md) | 12 | 6 | 7 | 10.182 | 38.879 | 45.462 | 10.614 | 10.647 |
| Familiar | [BO](../periodic/applications/BO/README.md) | 12 | 6 | 4 | 8.201 | 38.098 | 39.353 | 8.822 | 7.788 |
| Familiar | [BP](../periodic/applications/BP/README.md) | 12 | 7 | 3 | 10.906 | 46.992 | 44.267 | 9.233 | 10.368 |
| Familiar | [BQ](../periodic/applications/BQ/README.md) | 12 | 5 | 5 | 10.903 | 43.485 | 46.229 | 9.672 | 10.733 |
| Familiar | [BT](../periodic/applications/BT/README.md) | 12 | 5 | 10 | 10.225 | 45.019 | 46.298 | 10.979 | 11.919 |
| Familiar | [BU](../periodic/applications/BU/README.md) | 12 | 8 | 7 | 9.389 | 40.947 | 37.428 | 8.721 | 10.562 |
| Familiar | [BW](../periodic/applications/BW/README.md) | 12 | 7 | 6 | 12.539 | 37.785 | 42.895 | 10.001 | 9.993 |
| Familiar | [BY](../periodic/applications/BY/README.md) | 12 | 6 | 3 | 9.049 | 39.622 | 38.974 | 9.721 | 8.736 |
| Familiar | [CI](../periodic/applications/CI/README.md) | 12 | 6 | 5 | 8.423 | 38.075 | 38.896 | 8.280 | 8.388 |
| Familiar | [CJ](../periodic/applications/CJ/README.md) | 12 | 3 | 8 | 10.068 | 40.637 | 43.439 | 12.136 | 9.707 |
| Familiar | [CO](../periodic/applications/CO/README.md) | 12 | 4 | 4 | 8.709 | 44.162 | 45.000 | 9.279 | 8.322 |
| Familiar | [CR](../periodic/applications/CR/README.md) | 12 | 7 | 4 | 9.453 | 40.002 | 38.895 | 9.036 | 8.936 |
| Familiar | [D](../periodic/applications/D/README.md) | 200,000 | 6 | 5 | 8.893 | 41.453 | 51.883 | 7.956 | 7.538 |
| Familiar | [G](../periodic/applications/G/README.md) | 200,000 | 4 | 4 | 12.431 | 40.542 | 65.611 | 13.531 | 12.288 |
| Familiar | [R](../periodic/applications/R/README.md) | 200,000 | 6 | 7 | 11.805 | 47.090 | 48.542 | 13.915 | 15.079 |
| Familiar | [V](../periodic/applications/V/README.md) | 200,000 | 7 | 3 | 12.604 | 45.476 | 79.457 | 12.401 | 10.112 |
| Familiar | [AA](../periodic/applications/AA/README.md) | 200,000 | 7 | 7 | 10.040 | 45.155 | 66.204 | 12.359 | 10.614 |
| Familiar | [AE](../periodic/applications/AE/README.md) | 200,000 | 8 | 8 | 11.164 | 42.714 | 48.830 | 10.898 | 10.263 |
| Familiar | [AM](../periodic/applications/AM/README.md) | 200,000 | 6 | 3 | 10.117 | 43.103 | 54.208 | 10.659 | 11.305 |
| Familiar | [AN](../periodic/applications/AN/README.md) | 200,000 | 5 | 8 | 10.677 | 38.348 | 52.667 | 9.514 | 10.348 |
| Familiar | [AS](../periodic/applications/AS/README.md) | 200,000 | 7 | 9 | 8.364 | 36.994 | 62.667 | 14.733 | 10.692 |
| Familiar | [AY](../periodic/applications/AY/README.md) | 200,000 | 6 | 8 | 12.421 | 43.933 | 57.892 | 13.479 | 12.458 |
| Familiar | [BD](../periodic/applications/BD/README.md) | 200,000 | 8 | 9 | 12.342 | 51.140 | 93.907 | 12.351 | 11.146 |
| Familiar | [BH](../periodic/applications/BH/README.md) | 200,000 | 8 | 4 | 8.670 | 47.125 | 60.276 | 10.715 | 11.454 |
| Familiar | [BJ](../periodic/applications/BJ/README.md) | 200,000 | 6 | 7 | 8.768 | 38.111 | 50.307 | 8.992 | 9.855 |
| Familiar | [BO](../periodic/applications/BO/README.md) | 200,000 | 6 | 4 | 14.140 | 41.834 | 63.912 | 12.198 | 12.629 |
| Familiar | [BP](../periodic/applications/BP/README.md) | 200,000 | 7 | 3 | 8.313 | 40.737 | 57.924 | 9.207 | 9.799 |
| Familiar | [BQ](../periodic/applications/BQ/README.md) | 200,000 | 5 | 5 | 11.792 | 43.813 | 65.931 | 11.374 | 14.441 |
| Familiar | [BT](../periodic/applications/BT/README.md) | 200,000 | 5 | 10 | 11.783 | 43.463 | 56.782 | 11.260 | 10.168 |
| Familiar | [BU](../periodic/applications/BU/README.md) | 200,000 | 8 | 7 | 12.627 | 40.581 | 57.271 | 9.757 | 10.152 |
| Familiar | [BW](../periodic/applications/BW/README.md) | 200,000 | 7 | 6 | 12.448 | 42.103 | 68.445 | 15.242 | 12.041 |
| Familiar | [BY](../periodic/applications/BY/README.md) | 200,000 | 6 | 3 | 13.042 | 43.097 | 56.746 | 12.537 | 13.347 |
| Familiar | [CI](../periodic/applications/CI/README.md) | 200,000 | 6 | 5 | 8.779 | 39.731 | 53.095 | 9.427 | 9.499 |
| Familiar | [CJ](../periodic/applications/CJ/README.md) | 200,000 | 3 | 8 | 10.095 | 44.415 | 54.900 | 9.715 | 10.664 |
| Familiar | [CO](../periodic/applications/CO/README.md) | 200,000 | 4 | 4 | 9.873 | 41.063 | 57.997 | 11.565 | 9.128 |
| Familiar | [CR](../periodic/applications/CR/README.md) | 200,000 | 7 | 4 | 11.353 | 45.818 | 51.222 | 10.762 | 12.773 |
| Familiar | [D](../periodic/applications/D/README.md) | 2,000,000 | 6 | 5 | 12.638 | 40.184 | 147.908 | 12.473 | 12.215 |
| Familiar | [G](../periodic/applications/G/README.md) | 2,000,000 | 4 | 4 | 12.213 | 47.251 | 243.820 | 14.079 | 13.449 |
| Familiar | [R](../periodic/applications/R/README.md) | 2,000,000 | 6 | 7 | 13.447 | 42.631 | 101.384 | 13.137 | 16.519 |
| Familiar | [V](../periodic/applications/V/README.md) | 2,000,000 | 7 | 3 | 14.681 | 49.031 | 451.183 | 16.820 | 17.229 |
| Familiar | [AA](../periodic/applications/AA/README.md) | 2,000,000 | 7 | 7 | 13.918 | 47.172 | 274.022 | 12.357 | 12.540 |
| Familiar | [AE](../periodic/applications/AE/README.md) | 2,000,000 | 8 | 8 | 11.934 | 41.976 | 110.705 | 11.368 | 13.271 |
| Familiar | [AM](../periodic/applications/AM/README.md) | 2,000,000 | 6 | 3 | 10.384 | 40.416 | 146.821 | 10.455 | 12.316 |
| Familiar | [AN](../periodic/applications/AN/README.md) | 2,000,000 | 5 | 8 | 14.346 | 47.134 | 185.436 | 11.201 | 12.457 |
| Familiar | [AS](../periodic/applications/AS/README.md) | 2,000,000 | 7 | 9 | 12.677 | 45.135 | 209.802 | 13.315 | 8.321 |
| Familiar | [AY](../periodic/applications/AY/README.md) | 2,000,000 | 6 | 8 | 12.922 | 43.594 | 210.811 | 12.299 | 12.201 |
| Familiar | [BD](../periodic/applications/BD/README.md) | 2,000,000 | 8 | 9 | 8.463 | 51.109 | 627.546 | 14.515 | 19.030 |
| Familiar | [BH](../periodic/applications/BH/README.md) | 2,000,000 | 8 | 4 | 13.545 | 45.527 | 267.279 | 9.920 | 12.813 |
| Familiar | [BJ](../periodic/applications/BJ/README.md) | 2,000,000 | 6 | 7 | 12.751 | 46.203 | 148.217 | 10.086 | 10.670 |
| Familiar | [BO](../periodic/applications/BO/README.md) | 2,000,000 | 6 | 4 | 13.569 | 44.433 | 152.034 | 14.829 | 9.872 |
| Familiar | [BP](../periodic/applications/BP/README.md) | 2,000,000 | 7 | 3 | 10.409 | 41.577 | 208.489 | 10.090 | 11.219 |
| Familiar | [BQ](../periodic/applications/BQ/README.md) | 2,000,000 | 5 | 5 | 10.860 | 49.337 | 276.383 | 12.155 | 10.963 |
| Familiar | [BT](../periodic/applications/BT/README.md) | 2,000,000 | 5 | 10 | 11.189 | 49.699 | 178.098 | 13.660 | 21.851 |
| Familiar | [BU](../periodic/applications/BU/README.md) | 2,000,000 | 8 | 7 | 10.675 | 49.094 | 232.721 | 15.315 | 12.890 |
| Familiar | [BW](../periodic/applications/BW/README.md) | 2,000,000 | 7 | 6 | 14.874 | 47.573 | 301.249 | 19.444 | 12.611 |
| Familiar | [BY](../periodic/applications/BY/README.md) | 2,000,000 | 6 | 3 | 12.187 | 38.736 | 170.095 | 14.276 | 11.440 |
| Familiar | [CI](../periodic/applications/CI/README.md) | 2,000,000 | 6 | 5 | 11.068 | 55.184 | 189.929 | 20.406 | 14.002 |
| Familiar | [CJ](../periodic/applications/CJ/README.md) | 2,000,000 | 3 | 8 | 13.155 | 47.340 | 153.324 | 19.023 | 15.432 |
| Familiar | [CO](../periodic/applications/CO/README.md) | 2,000,000 | 4 | 4 | 13.853 | 49.018 | 279.570 | 12.271 | 11.201 |
| Familiar | [CR](../periodic/applications/CR/README.md) | 2,000,000 | 7 | 4 | 11.887 | 49.917 | 159.905 | 12.236 | 16.331 |
| Familiar | [D](../periodic/applications/D/README.md) | 10¹⁵ | 6 | 5 | 9.459 | 42.131 | — | 9.069 | 8.765 |
| Familiar | [G](../periodic/applications/G/README.md) | 10¹⁵ | 4 | 4 | 8.680 | 41.619 | — | 8.380 | 8.829 |
| Familiar | [R](../periodic/applications/R/README.md) | 10¹⁵ | 6 | 7 | 10.925 | 41.792 | — | 12.579 | 13.687 |
| Familiar | [V](../periodic/applications/V/README.md) | 10¹⁵ | 7 | 3 | 8.984 | 38.313 | — | 8.598 | 8.624 |
| Familiar | [AA](../periodic/applications/AA/README.md) | 10¹⁵ | 7 | 7 | 8.896 | 37.854 | — | 8.617 | 9.839 |
| Familiar | [AE](../periodic/applications/AE/README.md) | 10¹⁵ | 8 | 8 | 11.101 | 40.441 | — | 8.577 | 7.803 |
| Familiar | [AM](../periodic/applications/AM/README.md) | 10¹⁵ | 6 | 3 | 9.755 | 41.330 | — | 11.005 | 9.202 |
| Familiar | [AN](../periodic/applications/AN/README.md) | 10¹⁵ | 5 | 8 | 9.084 | 41.192 | — | 8.771 | 9.120 |
| Familiar | [AS](../periodic/applications/AS/README.md) | 10¹⁵ | 7 | 9 | 10.740 | 42.721 | — | 10.440 | 12.104 |
| Familiar | [AY](../periodic/applications/AY/README.md) | 10¹⁵ | 6 | 8 | 11.805 | 39.610 | — | 10.472 | 8.680 |
| Familiar | [BD](../periodic/applications/BD/README.md) | 10¹⁵ | 8 | 9 | 10.428 | 42.925 | — | 10.324 | 11.379 |
| Familiar | [BH](../periodic/applications/BH/README.md) | 10¹⁵ | 8 | 4 | 8.142 | 43.548 | — | 10.778 | 12.478 |
| Familiar | [BJ](../periodic/applications/BJ/README.md) | 10¹⁵ | 6 | 7 | 10.746 | 47.938 | — | 12.173 | 12.016 |
| Familiar | [BO](../periodic/applications/BO/README.md) | 10¹⁵ | 6 | 4 | 9.026 | 39.810 | — | 10.178 | 10.789 |
| Familiar | [BP](../periodic/applications/BP/README.md) | 10¹⁵ | 7 | 3 | 12.013 | 44.941 | — | 8.639 | 9.407 |
| Familiar | [BQ](../periodic/applications/BQ/README.md) | 10¹⁵ | 5 | 5 | 8.553 | 37.940 | — | 8.231 | 12.074 |
| Familiar | [BT](../periodic/applications/BT/README.md) | 10¹⁵ | 5 | 10 | 9.882 | 41.599 | — | 10.750 | 9.646 |
| Familiar | [BU](../periodic/applications/BU/README.md) | 10¹⁵ | 8 | 7 | 10.380 | 42.136 | — | 9.130 | 9.419 |
| Familiar | [BW](../periodic/applications/BW/README.md) | 10¹⁵ | 7 | 6 | 8.687 | 43.008 | — | 10.423 | 11.312 |
| Familiar | [BY](../periodic/applications/BY/README.md) | 10¹⁵ | 6 | 3 | 10.458 | 42.906 | — | 8.758 | 9.633 |
| Familiar | [CI](../periodic/applications/CI/README.md) | 10¹⁵ | 6 | 5 | 9.614 | 41.027 | — | 9.232 | 10.455 |
| Familiar | [CJ](../periodic/applications/CJ/README.md) | 10¹⁵ | 3 | 8 | 10.558 | 39.979 | — | 10.956 | 10.906 |
| Familiar | [CO](../periodic/applications/CO/README.md) | 10¹⁵ | 4 | 4 | 8.586 | 42.944 | — | 11.273 | 9.356 |
| Familiar | [CR](../periodic/applications/CR/README.md) | 10¹⁵ | 7 | 4 | 8.622 | 37.891 | — | 7.654 | 8.441 |
