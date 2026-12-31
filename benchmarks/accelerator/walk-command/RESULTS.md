# Weighted paths from launch to exit

[Plan](DESIGN.md) · [Selection](SCREEN.md) · [Verification](audit.py) · [Pass one](measurements/commands-1.jsonl) · [Pass two](measurements/commands-2.jsonl) · [Cross-checks](measurements/probes.jsonl)

On 96 reserved jobs the installed Python solver took 4.675× and 3.939× the time of the selected Go command in total. The command finished sooner on 96 and 96 jobs. On the short tests the direct Python loop took 4.981× and 4.071× as long. On the large tests the direct walk took 8.507× and 6.526× as long.

A uses reader AE and route solver AA. The general Go control B uses AS and took 1.051× and 1.001× as long on the full reserved group. X is a different compiled shortcut written for each familiar example. It shares a test binary with B. P runs the portable [0.27.0 package](https://github.com/hugolikesC/speedups/releases/tag/v0.27.0). D applies a literal Python loop for the short and large groups.

Short jobs have 24 states and three requests of up to six steps. Single jobs have 8,192 states and one request for 10¹⁵ steps. Large jobs have 4,096 states and 128 requests of up to 16,384 steps. Batch jobs have 8,192 states and 1,024 requests of up to 10¹⁵ steps. Every comparison includes reading the graph and requests and printing every answer. No ratios are inferred for omitted literal walks.

All 7,680 launches returned the expected result. The passes used CPython 3.13.18 and 3.15.3 on one Apple Silicon Mac with the same native executables. Each job ran in five shuffled blocks. The second pass reversed both orders. Times include launching a new process, loading prepared data, computing, capturing output and exiting. Installation, builds, preparing the files and result checks are outside the timer. The operating system may cache files. Cross-language comparisons include interpreter startup and other implementation differences.

## Ratios by size

A ratio greater than one favors A. Divide the sum of the rival’s job medians by the sum for A on the same inputs. Low and high give the extreme individual ratios. Each scale has 24 inputs.

| Pass | Set | Size | Rival | A ms | Rival ms | Ratio | Wins | Ties | Losses | Low | High |
| ---: | --- | ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | Reserved | Short | P | 227.007 | 1062.661 | 4.681× | 24 | 0 | 0 | 3.786× | 5.538× |
| 1 | Reserved | Short | D | 227.007 | 1130.811 | 4.981× | 24 | 0 | 0 | 3.810× | 7.079× |
| 1 | Reserved | Short | B | 227.007 | 239.643 | 1.056× | 15 | 0 | 9 | 0.890× | 1.408× |
| 1 | Reserved | Single | P | 244.739 | 1119.690 | 4.575× | 24 | 0 | 0 | 3.563× | 5.756× |
| 1 | Reserved | Single | B | 244.739 | 260.307 | 1.064× | 16 | 0 | 8 | 0.810× | 1.690× |
| 1 | Reserved | Large | P | 273.153 | 1232.512 | 4.512× | 24 | 0 | 0 | 3.241× | 6.267× |
| 1 | Reserved | Large | D | 273.153 | 2323.744 | 8.507× | 24 | 0 | 0 | 6.443× | 12.742× |
| 1 | Reserved | Large | B | 273.153 | 288.966 | 1.058× | 16 | 0 | 8 | 0.739× | 1.764× |
| 1 | Reserved | Batch | P | 248.714 | 1230.142 | 4.946× | 24 | 0 | 0 | 3.534× | 7.747× |
| 1 | Reserved | Batch | B | 248.714 | 255.104 | 1.026× | 11 | 0 | 13 | 0.685× | 1.702× |
| 1 | Familiar | Short | P | 231.231 | 1057.441 | 4.573× | 24 | 0 | 0 | 3.474× | 5.860× |
| 1 | Familiar | Short | D | 231.231 | 1072.852 | 4.640× | 24 | 0 | 0 | 3.533× | 5.351× |
| 1 | Familiar | Short | B | 231.231 | 231.142 | 1.000× | 11 | 0 | 13 | 0.805× | 1.403× |
| 1 | Familiar | Short | X | 231.231 | 233.060 | 1.008× | 13 | 0 | 11 | 0.669× | 1.400× |
| 1 | Familiar | Single | P | 238.363 | 1150.868 | 4.828× | 24 | 0 | 0 | 3.828× | 6.346× |
| 1 | Familiar | Single | B | 238.363 | 239.442 | 1.005× | 11 | 0 | 13 | 0.866× | 1.362× |
| 1 | Familiar | Single | X | 238.363 | 240.188 | 1.008× | 13 | 0 | 11 | 0.752× | 1.294× |
| 1 | Familiar | Large | P | 279.269 | 1200.269 | 4.298× | 24 | 0 | 0 | 2.940× | 5.726× |
| 1 | Familiar | Large | D | 279.269 | 2322.197 | 8.315× | 24 | 0 | 0 | 5.407× | 14.377× |
| 1 | Familiar | Large | B | 279.269 | 266.463 | 0.954× | 10 | 0 | 14 | 0.643× | 1.295× |
| 1 | Familiar | Large | X | 279.269 | 282.012 | 1.010× | 12 | 0 | 12 | 0.742× | 1.364× |
| 1 | Familiar | Batch | P | 239.219 | 1180.049 | 4.933× | 24 | 0 | 0 | 4.189× | 6.185× |
| 1 | Familiar | Batch | B | 239.219 | 248.101 | 1.037× | 16 | 0 | 8 | 0.845× | 1.309× |
| 1 | Familiar | Batch | X | 239.219 | 239.895 | 1.003× | 11 | 0 | 13 | 0.890× | 1.184× |
| 2 | Reserved | Short | P | 248.633 | 997.535 | 4.012× | 24 | 0 | 0 | 3.099× | 5.006× |
| 2 | Reserved | Short | D | 248.633 | 1012.139 | 4.071× | 24 | 0 | 0 | 3.223× | 5.056× |
| 2 | Reserved | Short | B | 248.633 | 251.934 | 1.013× | 13 | 0 | 11 | 0.664× | 1.474× |
| 2 | Reserved | Single | P | 252.279 | 1065.989 | 4.225× | 24 | 0 | 0 | 3.484× | 5.253× |
| 2 | Reserved | Single | B | 252.279 | 248.836 | 0.986× | 10 | 0 | 14 | 0.756× | 1.405× |
| 2 | Reserved | Large | P | 314.907 | 1125.437 | 3.574× | 24 | 0 | 0 | 2.393× | 5.842× |
| 2 | Reserved | Large | D | 314.907 | 2054.982 | 6.526× | 24 | 0 | 0 | 4.408× | 10.418× |
| 2 | Reserved | Large | B | 314.907 | 320.636 | 1.018× | 14 | 0 | 10 | 0.718× | 1.630× |
| 2 | Reserved | Batch | P | 281.338 | 1132.440 | 4.025× | 24 | 0 | 0 | 2.951× | 5.322× |
| 2 | Reserved | Batch | B | 281.338 | 276.610 | 0.983× | 10 | 0 | 14 | 0.855× | 1.253× |
| 2 | Familiar | Short | P | 245.267 | 1022.968 | 4.171× | 24 | 0 | 0 | 2.889× | 5.082× |
| 2 | Familiar | Short | D | 245.267 | 1023.488 | 4.173× | 24 | 0 | 0 | 3.018× | 5.217× |
| 2 | Familiar | Short | B | 245.267 | 235.836 | 0.962× | 13 | 0 | 11 | 0.594× | 1.253× |
| 2 | Familiar | Short | X | 245.267 | 248.922 | 1.015× | 12 | 0 | 12 | 0.707× | 1.309× |
| 2 | Familiar | Single | P | 246.110 | 1054.081 | 4.283× | 24 | 0 | 0 | 3.488× | 5.205× |
| 2 | Familiar | Single | B | 246.110 | 250.671 | 1.019× | 16 | 0 | 8 | 0.660× | 1.244× |
| 2 | Familiar | Single | X | 246.110 | 241.651 | 0.982× | 13 | 0 | 11 | 0.725× | 1.204× |
| 2 | Familiar | Large | P | 286.269 | 1147.751 | 4.009× | 24 | 0 | 0 | 2.535× | 5.288× |
| 2 | Familiar | Large | D | 286.269 | 1997.905 | 6.979× | 24 | 0 | 0 | 4.515× | 10.123× |
| 2 | Familiar | Large | B | 286.269 | 292.581 | 1.022× | 16 | 0 | 8 | 0.567× | 1.535× |
| 2 | Familiar | Large | X | 286.269 | 298.624 | 1.043× | 14 | 0 | 10 | 0.737× | 1.651× |
| 2 | Familiar | Batch | P | 265.823 | 1119.610 | 4.212× | 24 | 0 | 0 | 2.799× | 4.933× |
| 2 | Familiar | Batch | B | 265.823 | 272.543 | 1.025× | 12 | 0 | 12 | 0.746× | 1.485× |
| 2 | Familiar | Batch | X | 265.823 | 270.124 | 1.016× | 12 | 0 | 12 | 0.704× | 1.774× |

## Twofold target

Require a ratio of at least two and no loss greater than 10% on either pass. The same rule applies to each rival.

| Set | Size | P | D | B | X |
| --- | ---: | --- | --- | --- | --- |
| Reserved | Short | Yes | Yes | No | — |
| Reserved | Single | Yes | — | No | — |
| Reserved | Large | Yes | Yes | No | — |
| Reserved | Batch | Yes | — | No | — |
| Familiar | Short | Yes | Yes | No | No |
| Familiar | Single | Yes | — | No | No |
| Familiar | Large | Yes | Yes | No | No |
| Familiar | Batch | Yes | — | No | No |

## Executable fingerprints

* A used SHA-256 `6c2005ad0f4b6b505e8f16eedec071330cacc3eb495c9a3542a5c3ec21a770e0`.
* B and X used SHA-256 `55f553a712ca8eb93eeefc5580804e7da7aed3337dd65f6324dfc441b6480fad`.

## Pass 1 medians in milliseconds

| Set | Task | Size | States | Requests | A | P | D | B | X |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Reserved | [D](new/D/README.md) | Short | 24 | 3 | 9.841 | 45.316 | 44.595 | 8.758 | — |
| Reserved | [G](new/G/README.md) | Short | 24 | 3 | 12.224 | 46.283 | 46.568 | 12.244 | — |
| Reserved | [R](new/R/README.md) | Short | 24 | 3 | 8.983 | 44.406 | 49.976 | 11.742 | — |
| Reserved | [V](new/V/README.md) | Short | 24 | 3 | 9.726 | 44.221 | 48.291 | 9.884 | — |
| Reserved | [AA](new/AA/README.md) | Short | 24 | 3 | 11.170 | 47.585 | 43.115 | 11.364 | — |
| Reserved | [AE](new/AE/README.md) | Short | 24 | 3 | 8.806 | 44.541 | 62.339 | 10.126 | — |
| Reserved | [AM](new/AM/README.md) | Short | 24 | 3 | 8.577 | 41.166 | 50.575 | 9.607 | — |
| Reserved | [AN](new/AN/README.md) | Short | 24 | 3 | 9.698 | 45.337 | 44.531 | 10.844 | — |
| Reserved | [AS](new/AS/README.md) | Short | 24 | 3 | 9.287 | 43.333 | 46.074 | 9.530 | — |
| Reserved | [AY](new/AY/README.md) | Short | 24 | 3 | 9.425 | 40.173 | 42.927 | 9.405 | — |
| Reserved | [BD](new/BD/README.md) | Short | 24 | 3 | 9.233 | 41.375 | 49.444 | 8.461 | — |
| Reserved | [BH](new/BH/README.md) | Short | 24 | 3 | 9.265 | 44.647 | 44.574 | 8.690 | — |
| Reserved | [BJ](new/BJ/README.md) | Short | 24 | 3 | 8.641 | 42.218 | 41.364 | 8.465 | — |
| Reserved | [BO](new/BO/README.md) | Short | 24 | 3 | 7.819 | 37.662 | 38.190 | 7.876 | — |
| Reserved | [BP](new/BP/README.md) | Short | 24 | 3 | 10.058 | 46.026 | 48.395 | 12.590 | — |
| Reserved | [BQ](new/BQ/README.md) | Short | 24 | 3 | 8.536 | 41.468 | 41.483 | 9.212 | — |
| Reserved | [BT](new/BT/README.md) | Short | 24 | 3 | 8.254 | 40.651 | 41.712 | 8.433 | — |
| Reserved | [BU](new/BU/README.md) | Short | 24 | 3 | 9.107 | 49.066 | 56.185 | 12.826 | — |
| Reserved | [BW](new/BW/README.md) | Short | 24 | 3 | 10.996 | 47.062 | 48.980 | 10.711 | — |
| Reserved | [BY](new/BY/README.md) | Short | 24 | 3 | 8.793 | 43.176 | 46.403 | 8.393 | — |
| Reserved | [CI](new/CI/README.md) | Short | 24 | 3 | 9.703 | 45.604 | 49.314 | 8.870 | — |
| Reserved | [CJ](new/CJ/README.md) | Short | 24 | 3 | 8.616 | 47.717 | 45.798 | 9.790 | — |
| Reserved | [CO](new/CO/README.md) | Short | 24 | 3 | 10.477 | 47.985 | 46.471 | 12.092 | — |
| Reserved | [CR](new/CR/README.md) | Short | 24 | 3 | 9.775 | 45.643 | 53.507 | 9.729 | — |
| Reserved | [D](new/D/README.md) | Single | 8,192 | 1 | 8.568 | 45.894 | — | 10.483 | — |
| Reserved | [G](new/G/README.md) | Single | 8,192 | 1 | 8.791 | 44.101 | — | 8.913 | — |
| Reserved | [R](new/R/README.md) | Single | 8,192 | 1 | 8.880 | 42.848 | — | 8.965 | — |
| Reserved | [V](new/V/README.md) | Single | 8,192 | 1 | 10.512 | 44.587 | — | 9.426 | — |
| Reserved | [AA](new/AA/README.md) | Single | 8,192 | 1 | 9.713 | 55.685 | — | 11.840 | — |
| Reserved | [AE](new/AE/README.md) | Single | 8,192 | 1 | 9.731 | 49.421 | — | 13.766 | — |
| Reserved | [AM](new/AM/README.md) | Single | 8,192 | 1 | 10.686 | 44.076 | — | 14.424 | — |
| Reserved | [AN](new/AN/README.md) | Single | 8,192 | 1 | 11.990 | 51.181 | — | 20.258 | — |
| Reserved | [AS](new/AS/README.md) | Single | 8,192 | 1 | 8.398 | 48.335 | — | 8.578 | — |
| Reserved | [AY](new/AY/README.md) | Single | 8,192 | 1 | 10.469 | 46.795 | — | 10.483 | — |
| Reserved | [BD](new/BD/README.md) | Single | 8,192 | 1 | 9.053 | 46.547 | — | 8.629 | — |
| Reserved | [BH](new/BH/README.md) | Single | 8,192 | 1 | 9.339 | 44.870 | — | 8.690 | — |
| Reserved | [BJ](new/BJ/README.md) | Single | 8,192 | 1 | 10.631 | 46.417 | — | 10.855 | — |
| Reserved | [BO](new/BO/README.md) | Single | 8,192 | 1 | 10.278 | 44.670 | — | 9.616 | — |
| Reserved | [BP](new/BP/README.md) | Single | 8,192 | 1 | 9.917 | 46.219 | — | 9.982 | — |
| Reserved | [BQ](new/BQ/README.md) | Single | 8,192 | 1 | 11.593 | 44.905 | — | 9.391 | — |
| Reserved | [BT](new/BT/README.md) | Single | 8,192 | 1 | 8.212 | 42.920 | — | 9.130 | — |
| Reserved | [BU](new/BU/README.md) | Single | 8,192 | 1 | 11.891 | 48.092 | — | 12.228 | — |
| Reserved | [BW](new/BW/README.md) | Single | 8,192 | 1 | 11.101 | 43.478 | — | 10.549 | — |
| Reserved | [BY](new/BY/README.md) | Single | 8,192 | 1 | 9.567 | 47.289 | — | 10.096 | — |
| Reserved | [CI](new/CI/README.md) | Single | 8,192 | 1 | 12.153 | 45.659 | — | 11.588 | — |
| Reserved | [CJ](new/CJ/README.md) | Single | 8,192 | 1 | 13.815 | 49.216 | — | 12.173 | — |
| Reserved | [CO](new/CO/README.md) | Single | 8,192 | 1 | 9.824 | 50.641 | — | 10.212 | — |
| Reserved | [CR](new/CR/README.md) | Single | 8,192 | 1 | 9.628 | 45.844 | — | 10.030 | — |
| Reserved | [D](new/D/README.md) | Large | 4,096 | 128 | 14.890 | 48.261 | 96.760 | 14.584 | — |
| Reserved | [G](new/G/README.md) | Large | 4,096 | 128 | 12.953 | 49.465 | 89.802 | 12.127 | — |
| Reserved | [R](new/R/README.md) | Large | 4,096 | 128 | 10.810 | 53.274 | 95.431 | 12.245 | — |
| Reserved | [V](new/V/README.md) | Large | 4,096 | 128 | 8.868 | 47.427 | 103.677 | 9.444 | — |
| Reserved | [AA](new/AA/README.md) | Large | 4,096 | 128 | 11.062 | 56.675 | 93.016 | 10.251 | — |
| Reserved | [AE](new/AE/README.md) | Large | 4,096 | 128 | 11.092 | 53.824 | 90.556 | 11.678 | — |
| Reserved | [AM](new/AM/README.md) | Large | 4,096 | 128 | 10.914 | 50.954 | 96.921 | 11.062 | — |
| Reserved | [AN](new/AN/README.md) | Large | 4,096 | 128 | 11.289 | 50.959 | 99.320 | 12.554 | — |
| Reserved | [AS](new/AS/README.md) | Large | 4,096 | 128 | 12.268 | 53.350 | 98.512 | 13.697 | — |
| Reserved | [AY](new/AY/README.md) | Large | 4,096 | 128 | 9.407 | 53.740 | 87.349 | 11.079 | — |
| Reserved | [BD](new/BD/README.md) | Large | 4,096 | 128 | 9.984 | 48.422 | 92.239 | 9.862 | — |
| Reserved | [BH](new/BH/README.md) | Large | 4,096 | 128 | 10.798 | 52.285 | 99.187 | 17.907 | — |
| Reserved | [BJ](new/BJ/README.md) | Large | 4,096 | 128 | 14.575 | 53.338 | 93.906 | 10.770 | — |
| Reserved | [BO](new/BO/README.md) | Large | 4,096 | 128 | 13.862 | 54.480 | 98.156 | 15.503 | — |
| Reserved | [BP](new/BP/README.md) | Large | 4,096 | 128 | 12.565 | 48.757 | 91.465 | 12.838 | — |
| Reserved | [BQ](new/BQ/README.md) | Large | 4,096 | 128 | 10.496 | 49.899 | 90.961 | 11.638 | — |
| Reserved | [BT](new/BT/README.md) | Large | 4,096 | 128 | 10.208 | 43.487 | 100.363 | 10.827 | — |
| Reserved | [BU](new/BU/README.md) | Large | 4,096 | 128 | 14.141 | 52.015 | 96.779 | 12.376 | — |
| Reserved | [BW](new/BW/README.md) | Large | 4,096 | 128 | 10.903 | 55.060 | 117.644 | 9.254 | — |
| Reserved | [BY](new/BY/README.md) | Large | 4,096 | 128 | 11.703 | 53.277 | 96.561 | 13.120 | — |
| Reserved | [CI](new/CI/README.md) | Large | 4,096 | 128 | 11.222 | 51.076 | 97.488 | 11.228 | — |
| Reserved | [CJ](new/CJ/README.md) | Large | 4,096 | 128 | 8.786 | 55.061 | 111.941 | 15.496 | — |
| Reserved | [CO](new/CO/README.md) | Large | 4,096 | 128 | 10.728 | 50.597 | 93.325 | 9.494 | — |
| Reserved | [CR](new/CR/README.md) | Large | 4,096 | 128 | 9.630 | 46.828 | 92.385 | 9.933 | — |
| Reserved | [D](new/D/README.md) | Batch | 8,192 | 1,024 | 9.354 | 54.590 | — | 10.403 | — |
| Reserved | [G](new/G/README.md) | Batch | 8,192 | 1,024 | 9.087 | 44.449 | — | 9.495 | — |
| Reserved | [R](new/R/README.md) | Batch | 8,192 | 1,024 | 9.427 | 73.032 | — | 12.109 | — |
| Reserved | [V](new/V/README.md) | Batch | 8,192 | 1,024 | 10.833 | 52.939 | — | 9.949 | — |
| Reserved | [AA](new/AA/README.md) | Batch | 8,192 | 1,024 | 10.980 | 55.278 | — | 11.978 | — |
| Reserved | [AE](new/AE/README.md) | Batch | 8,192 | 1,024 | 11.214 | 52.477 | — | 10.855 | — |
| Reserved | [AM](new/AM/README.md) | Batch | 8,192 | 1,024 | 10.220 | 47.968 | — | 10.773 | — |
| Reserved | [AN](new/AN/README.md) | Batch | 8,192 | 1,024 | 9.216 | 49.809 | — | 8.569 | — |
| Reserved | [AS](new/AS/README.md) | Batch | 8,192 | 1,024 | 11.390 | 50.426 | — | 12.445 | — |
| Reserved | [AY](new/AY/README.md) | Batch | 8,192 | 1,024 | 10.409 | 51.150 | — | 9.842 | — |
| Reserved | [BD](new/BD/README.md) | Batch | 8,192 | 1,024 | 13.701 | 48.422 | — | 9.379 | — |
| Reserved | [BH](new/BH/README.md) | Batch | 8,192 | 1,024 | 12.308 | 49.766 | — | 10.582 | — |
| Reserved | [BJ](new/BJ/README.md) | Batch | 8,192 | 1,024 | 13.341 | 56.888 | — | 11.831 | — |
| Reserved | [BO](new/BO/README.md) | Batch | 8,192 | 1,024 | 9.425 | 43.005 | — | 9.040 | — |
| Reserved | [BP](new/BP/README.md) | Batch | 8,192 | 1,024 | 9.016 | 47.418 | — | 9.388 | — |
| Reserved | [BQ](new/BQ/README.md) | Batch | 8,192 | 1,024 | 9.740 | 50.906 | — | 11.060 | — |
| Reserved | [BT](new/BT/README.md) | Batch | 8,192 | 1,024 | 11.335 | 50.601 | — | 10.242 | — |
| Reserved | [BU](new/BU/README.md) | Batch | 8,192 | 1,024 | 10.548 | 47.970 | — | 12.591 | — |
| Reserved | [BW](new/BW/README.md) | Batch | 8,192 | 1,024 | 8.929 | 50.345 | — | 11.272 | — |
| Reserved | [BY](new/BY/README.md) | Batch | 8,192 | 1,024 | 9.559 | 47.444 | — | 9.292 | — |
| Reserved | [CI](new/CI/README.md) | Batch | 8,192 | 1,024 | 10.771 | 49.955 | — | 10.596 | — |
| Reserved | [CJ](new/CJ/README.md) | Batch | 8,192 | 1,024 | 8.044 | 49.518 | — | 13.693 | — |
| Reserved | [CO](new/CO/README.md) | Batch | 8,192 | 1,024 | 9.247 | 55.708 | — | 9.200 | — |
| Reserved | [CR](new/CR/README.md) | Batch | 8,192 | 1,024 | 10.623 | 50.077 | — | 10.518 | — |
| Familiar | [D](../workflow-steps/applications/D/README.md) | Short | 24 | 3 | 9.370 | 42.532 | 47.373 | 10.266 | 9.520 |
| Familiar | [G](../workflow-steps/applications/G/README.md) | Short | 24 | 3 | 9.402 | 41.839 | 44.891 | 9.384 | 8.939 |
| Familiar | [R](../workflow-steps/applications/R/README.md) | Short | 24 | 3 | 10.597 | 49.113 | 46.389 | 9.738 | 9.897 |
| Familiar | [V](../workflow-steps/applications/V/README.md) | Short | 24 | 3 | 10.262 | 45.997 | 46.579 | 10.386 | 9.643 |
| Familiar | [AA](../workflow-steps/applications/AA/README.md) | Short | 24 | 3 | 12.995 | 45.143 | 45.915 | 11.980 | 13.843 |
| Familiar | [AE](../workflow-steps/applications/AE/README.md) | Short | 24 | 3 | 10.834 | 42.632 | 45.155 | 8.721 | 8.919 |
| Familiar | [AM](../workflow-steps/applications/AM/README.md) | Short | 24 | 3 | 9.183 | 44.333 | 42.927 | 9.094 | 9.810 |
| Familiar | [AN](../workflow-steps/applications/AN/README.md) | Short | 24 | 3 | 10.233 | 43.993 | 43.855 | 11.363 | 10.628 |
| Familiar | [AS](../workflow-steps/applications/AS/README.md) | Short | 24 | 3 | 8.357 | 48.972 | 43.323 | 8.768 | 9.991 |
| Familiar | [AY](../workflow-steps/applications/AY/README.md) | Short | 24 | 3 | 8.848 | 43.735 | 44.814 | 8.216 | 8.763 |
| Familiar | [BD](../workflow-steps/applications/BD/README.md) | Short | 24 | 3 | 10.264 | 49.759 | 44.497 | 9.697 | 10.823 |
| Familiar | [BH](../workflow-steps/applications/BH/README.md) | Short | 24 | 3 | 8.894 | 44.535 | 47.217 | 9.773 | 8.935 |
| Familiar | [BJ](../workflow-steps/applications/BJ/README.md) | Short | 24 | 3 | 8.288 | 42.622 | 44.349 | 11.628 | 9.074 |
| Familiar | [BO](../workflow-steps/applications/BO/README.md) | Short | 24 | 3 | 10.448 | 44.915 | 46.011 | 9.626 | 9.803 |
| Familiar | [BP](../workflow-steps/applications/BP/README.md) | Short | 24 | 3 | 8.985 | 39.252 | 44.321 | 8.392 | 9.475 |
| Familiar | [BQ](../workflow-steps/applications/BQ/README.md) | Short | 24 | 3 | 9.331 | 41.966 | 44.090 | 9.229 | 9.048 |
| Familiar | [BT](../workflow-steps/applications/BT/README.md) | Short | 24 | 3 | 9.103 | 42.843 | 44.130 | 9.511 | 8.366 |
| Familiar | [BU](../workflow-steps/applications/BU/README.md) | Short | 24 | 3 | 8.651 | 42.935 | 41.057 | 8.592 | 8.479 |
| Familiar | [BW](../workflow-steps/applications/BW/README.md) | Short | 24 | 3 | 8.305 | 43.606 | 43.182 | 8.344 | 11.629 |
| Familiar | [BY](../workflow-steps/applications/BY/README.md) | Short | 24 | 3 | 8.843 | 42.998 | 45.947 | 9.759 | 9.853 |
| Familiar | [CI](../workflow-steps/applications/CI/README.md) | Short | 24 | 3 | 9.884 | 41.707 | 44.395 | 8.697 | 9.699 |
| Familiar | [CJ](../workflow-steps/applications/CJ/README.md) | Short | 24 | 3 | 12.847 | 47.397 | 46.060 | 11.816 | 8.590 |
| Familiar | [CO](../workflow-steps/applications/CO/README.md) | Short | 24 | 3 | 8.063 | 39.376 | 39.396 | 8.226 | 8.714 |
| Familiar | [CR](../workflow-steps/applications/CR/README.md) | Short | 24 | 3 | 9.244 | 45.243 | 46.982 | 9.934 | 10.617 |
| Familiar | [D](../workflow-steps/applications/D/README.md) | Single | 8,192 | 1 | 8.232 | 52.237 | — | 8.972 | 9.796 |
| Familiar | [G](../workflow-steps/applications/G/README.md) | Single | 8,192 | 1 | 9.416 | 48.696 | — | 9.223 | 9.503 |
| Familiar | [R](../workflow-steps/applications/R/README.md) | Single | 8,192 | 1 | 9.445 | 45.709 | — | 10.557 | 9.417 |
| Familiar | [V](../workflow-steps/applications/V/README.md) | Single | 8,192 | 1 | 8.480 | 43.351 | — | 8.345 | 8.461 |
| Familiar | [AA](../workflow-steps/applications/AA/README.md) | Single | 8,192 | 1 | 9.489 | 45.868 | — | 9.561 | 10.359 |
| Familiar | [AE](../workflow-steps/applications/AE/README.md) | Single | 8,192 | 1 | 9.386 | 48.519 | — | 9.185 | 11.320 |
| Familiar | [AM](../workflow-steps/applications/AM/README.md) | Single | 8,192 | 1 | 8.624 | 41.946 | — | 8.404 | 8.798 |
| Familiar | [AN](../workflow-steps/applications/AN/README.md) | Single | 8,192 | 1 | 10.627 | 50.234 | — | 9.711 | 9.627 |
| Familiar | [AS](../workflow-steps/applications/AS/README.md) | Single | 8,192 | 1 | 8.735 | 43.875 | — | 9.596 | 8.346 |
| Familiar | [AY](../workflow-steps/applications/AY/README.md) | Single | 8,192 | 1 | 9.521 | 44.003 | — | 9.020 | 9.345 |
| Familiar | [BD](../workflow-steps/applications/BD/README.md) | Single | 8,192 | 1 | 9.427 | 46.348 | — | 9.712 | 9.968 |
| Familiar | [BH](../workflow-steps/applications/BH/README.md) | Single | 8,192 | 1 | 9.702 | 43.684 | — | 10.377 | 9.444 |
| Familiar | [BJ](../workflow-steps/applications/BJ/README.md) | Single | 8,192 | 1 | 11.319 | 48.576 | — | 10.519 | 11.465 |
| Familiar | [BO](../workflow-steps/applications/BO/README.md) | Single | 8,192 | 1 | 10.420 | 49.487 | — | 10.675 | 11.330 |
| Familiar | [BP](../workflow-steps/applications/BP/README.md) | Single | 8,192 | 1 | 9.271 | 43.659 | — | 8.027 | 8.697 |
| Familiar | [BQ](../workflow-steps/applications/BQ/README.md) | Single | 8,192 | 1 | 10.492 | 49.836 | — | 11.064 | 11.266 |
| Familiar | [BT](../workflow-steps/applications/BT/README.md) | Single | 8,192 | 1 | 9.693 | 50.866 | — | 13.204 | 12.545 |
| Familiar | [BU](../workflow-steps/applications/BU/README.md) | Single | 8,192 | 1 | 10.825 | 48.607 | — | 10.346 | 10.902 |
| Familiar | [BW](../workflow-steps/applications/BW/README.md) | Single | 8,192 | 1 | 9.804 | 49.862 | — | 10.106 | 9.648 |
| Familiar | [BY](../workflow-steps/applications/BY/README.md) | Single | 8,192 | 1 | 14.126 | 54.072 | — | 12.295 | 10.617 |
| Familiar | [CI](../workflow-steps/applications/CI/README.md) | Single | 8,192 | 1 | 8.483 | 42.956 | — | 8.476 | 8.580 |
| Familiar | [CJ](../workflow-steps/applications/CJ/README.md) | Single | 8,192 | 1 | 11.431 | 48.163 | — | 12.410 | 9.530 |
| Familiar | [CO](../workflow-steps/applications/CO/README.md) | Single | 8,192 | 1 | 10.407 | 59.770 | — | 9.203 | 10.208 |
| Familiar | [CR](../workflow-steps/applications/CR/README.md) | Single | 8,192 | 1 | 11.009 | 50.541 | — | 10.451 | 11.017 |
| Familiar | [D](../workflow-steps/applications/D/README.md) | Large | 4,096 | 128 | 8.628 | 46.083 | 124.053 | 8.872 | 8.994 |
| Familiar | [G](../workflow-steps/applications/G/README.md) | Large | 4,096 | 128 | 12.403 | 45.014 | 93.483 | 10.163 | 16.155 |
| Familiar | [R](../workflow-steps/applications/R/README.md) | Large | 4,096 | 128 | 9.324 | 49.410 | 90.819 | 11.276 | 10.543 |
| Familiar | [V](../workflow-steps/applications/V/README.md) | Large | 4,096 | 128 | 10.517 | 52.310 | 90.499 | 11.132 | 13.147 |
| Familiar | [AA](../workflow-steps/applications/AA/README.md) | Large | 4,096 | 128 | 14.402 | 61.850 | 93.625 | 13.858 | 12.483 |
| Familiar | [AE](../workflow-steps/applications/AE/README.md) | Large | 4,096 | 128 | 14.584 | 55.478 | 90.804 | 12.809 | 11.963 |
| Familiar | [AM](../workflow-steps/applications/AM/README.md) | Large | 4,096 | 128 | 11.652 | 53.189 | 99.985 | 9.707 | 13.316 |
| Familiar | [AN](../workflow-steps/applications/AN/README.md) | Large | 4,096 | 128 | 12.668 | 50.487 | 96.583 | 14.433 | 12.271 |
| Familiar | [AS](../workflow-steps/applications/AS/README.md) | Large | 4,096 | 128 | 14.271 | 60.186 | 105.024 | 14.113 | 14.955 |
| Familiar | [AY](../workflow-steps/applications/AY/README.md) | Large | 4,096 | 128 | 9.046 | 45.821 | 104.055 | 8.126 | 8.842 |
| Familiar | [BD](../workflow-steps/applications/BD/README.md) | Large | 4,096 | 128 | 13.043 | 49.656 | 91.140 | 10.863 | 12.381 |
| Familiar | [BH](../workflow-steps/applications/BH/README.md) | Large | 4,096 | 128 | 12.917 | 48.357 | 91.300 | 10.601 | 10.666 |
| Familiar | [BJ](../workflow-steps/applications/BJ/README.md) | Large | 4,096 | 128 | 9.078 | 49.644 | 96.901 | 8.011 | 12.383 |
| Familiar | [BO](../workflow-steps/applications/BO/README.md) | Large | 4,096 | 128 | 17.302 | 50.865 | 93.552 | 13.919 | 12.831 |
| Familiar | [BP](../workflow-steps/applications/BP/README.md) | Large | 4,096 | 128 | 10.949 | 44.883 | 95.326 | 8.405 | 11.066 |
| Familiar | [BQ](../workflow-steps/applications/BQ/README.md) | Large | 4,096 | 128 | 10.521 | 42.754 | 91.933 | 10.767 | 9.375 |
| Familiar | [BT](../workflow-steps/applications/BT/README.md) | Large | 4,096 | 128 | 8.393 | 48.061 | 92.849 | 10.869 | 9.320 |
| Familiar | [BU](../workflow-steps/applications/BU/README.md) | Large | 4,096 | 128 | 10.797 | 49.834 | 90.792 | 12.885 | 9.329 |
| Familiar | [BW](../workflow-steps/applications/BW/README.md) | Large | 4,096 | 128 | 9.139 | 50.234 | 110.447 | 9.831 | 11.426 |
| Familiar | [BY](../workflow-steps/applications/BY/README.md) | Large | 4,096 | 128 | 11.435 | 49.828 | 100.148 | 9.310 | 10.431 |
| Familiar | [CI](../workflow-steps/applications/CI/README.md) | Large | 4,096 | 128 | 9.783 | 46.516 | 99.146 | 12.080 | 9.756 |
| Familiar | [CJ](../workflow-steps/applications/CJ/README.md) | Large | 4,096 | 128 | 13.030 | 47.878 | 87.558 | 8.383 | 11.665 |
| Familiar | [CO](../workflow-steps/applications/CO/README.md) | Large | 4,096 | 128 | 12.562 | 50.205 | 98.060 | 12.185 | 13.005 |
| Familiar | [CR](../workflow-steps/applications/CR/README.md) | Large | 4,096 | 128 | 12.824 | 51.727 | 94.115 | 13.864 | 15.708 |
| Familiar | [D](../workflow-steps/applications/D/README.md) | Batch | 8,192 | 1,024 | 8.858 | 50.133 | — | 11.265 | 10.484 |
| Familiar | [G](../workflow-steps/applications/G/README.md) | Batch | 8,192 | 1,024 | 9.312 | 52.913 | — | 9.819 | 8.463 |
| Familiar | [R](../workflow-steps/applications/R/README.md) | Batch | 8,192 | 1,024 | 10.945 | 51.789 | — | 11.813 | 10.809 |
| Familiar | [V](../workflow-steps/applications/V/README.md) | Batch | 8,192 | 1,024 | 9.894 | 45.458 | — | 8.408 | 9.220 |
| Familiar | [AA](../workflow-steps/applications/AA/README.md) | Batch | 8,192 | 1,024 | 10.150 | 49.383 | — | 10.350 | 9.031 |
| Familiar | [AE](../workflow-steps/applications/AE/README.md) | Batch | 8,192 | 1,024 | 11.398 | 48.099 | — | 11.423 | 11.325 |
| Familiar | [AM](../workflow-steps/applications/AM/README.md) | Batch | 8,192 | 1,024 | 11.124 | 47.009 | — | 10.513 | 10.907 |
| Familiar | [AN](../workflow-steps/applications/AN/README.md) | Batch | 8,192 | 1,024 | 10.947 | 45.854 | — | 11.252 | 12.830 |
| Familiar | [AS](../workflow-steps/applications/AS/README.md) | Batch | 8,192 | 1,024 | 10.313 | 48.439 | — | 10.173 | 10.098 |
| Familiar | [AY](../workflow-steps/applications/AY/README.md) | Batch | 8,192 | 1,024 | 11.223 | 52.971 | — | 11.234 | 10.785 |
| Familiar | [BD](../workflow-steps/applications/BD/README.md) | Batch | 8,192 | 1,024 | 10.901 | 52.848 | — | 10.611 | 10.910 |
| Familiar | [BH](../workflow-steps/applications/BH/README.md) | Batch | 8,192 | 1,024 | 8.948 | 48.802 | — | 9.101 | 8.030 |
| Familiar | [BJ](../workflow-steps/applications/BJ/README.md) | Batch | 8,192 | 1,024 | 8.781 | 47.124 | — | 11.019 | 9.173 |
| Familiar | [BO](../workflow-steps/applications/BO/README.md) | Batch | 8,192 | 1,024 | 9.210 | 50.414 | — | 8.938 | 9.897 |
| Familiar | [BP](../workflow-steps/applications/BP/README.md) | Batch | 8,192 | 1,024 | 8.613 | 53.270 | — | 9.715 | 9.074 |
| Familiar | [BQ](../workflow-steps/applications/BQ/README.md) | Batch | 8,192 | 1,024 | 10.401 | 50.250 | — | 11.445 | 9.527 |
| Familiar | [BT](../workflow-steps/applications/BT/README.md) | Batch | 8,192 | 1,024 | 8.593 | 41.388 | — | 8.433 | 8.164 |
| Familiar | [BU](../workflow-steps/applications/BU/README.md) | Batch | 8,192 | 1,024 | 9.784 | 48.218 | — | 9.723 | 10.109 |
| Familiar | [BW](../workflow-steps/applications/BW/README.md) | Batch | 8,192 | 1,024 | 9.926 | 50.830 | — | 10.789 | 11.184 |
| Familiar | [BY](../workflow-steps/applications/BY/README.md) | Batch | 8,192 | 1,024 | 9.269 | 48.622 | — | 9.498 | 10.178 |
| Familiar | [CI](../workflow-steps/applications/CI/README.md) | Batch | 8,192 | 1,024 | 9.820 | 51.083 | — | 12.854 | 9.346 |
| Familiar | [CJ](../workflow-steps/applications/CJ/README.md) | Batch | 8,192 | 1,024 | 8.075 | 43.261 | — | 8.302 | 8.625 |
| Familiar | [CO](../workflow-steps/applications/CO/README.md) | Batch | 8,192 | 1,024 | 11.447 | 52.434 | — | 11.887 | 11.460 |
| Familiar | [CR](../workflow-steps/applications/CR/README.md) | Batch | 8,192 | 1,024 | 11.286 | 49.456 | — | 9.535 | 10.267 |

## Pass 2 medians in milliseconds

| Set | Task | Size | States | Requests | A | P | D | B | X |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Reserved | [D](new/D/README.md) | Short | 24 | 3 | 11.021 | 44.132 | 45.780 | 15.757 | — |
| Reserved | [G](new/G/README.md) | Short | 24 | 3 | 9.089 | 41.384 | 40.974 | 9.628 | — |
| Reserved | [R](new/R/README.md) | Short | 24 | 3 | 11.643 | 45.587 | 42.057 | 11.773 | — |
| Reserved | [V](new/V/README.md) | Short | 24 | 3 | 9.303 | 42.051 | 42.438 | 8.803 | — |
| Reserved | [AA](new/AA/README.md) | Short | 24 | 3 | 9.390 | 36.451 | 41.695 | 10.458 | — |
| Reserved | [AE](new/AE/README.md) | Short | 24 | 3 | 12.858 | 45.052 | 41.440 | 8.541 | — |
| Reserved | [AM](new/AM/README.md) | Short | 24 | 3 | 8.383 | 39.505 | 40.520 | 11.931 | — |
| Reserved | [AN](new/AN/README.md) | Short | 24 | 3 | 8.156 | 38.740 | 40.211 | 8.901 | — |
| Reserved | [AS](new/AS/README.md) | Short | 24 | 3 | 11.081 | 43.626 | 41.591 | 8.427 | — |
| Reserved | [AY](new/AY/README.md) | Short | 24 | 3 | 12.083 | 43.449 | 40.936 | 13.223 | — |
| Reserved | [BD](new/BD/README.md) | Short | 24 | 3 | 9.048 | 43.534 | 40.975 | 8.671 | — |
| Reserved | [BH](new/BH/README.md) | Short | 24 | 3 | 9.598 | 39.129 | 41.227 | 8.740 | — |
| Reserved | [BJ](new/BJ/README.md) | Short | 24 | 3 | 11.489 | 40.803 | 44.897 | 10.550 | — |
| Reserved | [BO](new/BO/README.md) | Short | 24 | 3 | 10.789 | 42.879 | 42.918 | 9.633 | — |
| Reserved | [BP](new/BP/README.md) | Short | 24 | 3 | 8.209 | 41.096 | 41.504 | 9.703 | — |
| Reserved | [BQ](new/BQ/README.md) | Short | 24 | 3 | 8.854 | 39.490 | 42.258 | 10.236 | — |
| Reserved | [BT](new/BT/README.md) | Short | 24 | 3 | 9.775 | 36.030 | 37.845 | 8.790 | — |
| Reserved | [BU](new/BU/README.md) | Short | 24 | 3 | 12.559 | 42.318 | 43.087 | 8.900 | — |
| Reserved | [BW](new/BW/README.md) | Short | 24 | 3 | 10.685 | 41.487 | 41.642 | 10.713 | — |
| Reserved | [BY](new/BY/README.md) | Short | 24 | 3 | 10.613 | 40.624 | 44.296 | 10.608 | — |
| Reserved | [CI](new/CI/README.md) | Short | 24 | 3 | 13.852 | 42.928 | 45.631 | 14.125 | — |
| Reserved | [CJ](new/CJ/README.md) | Short | 24 | 3 | 9.324 | 43.924 | 45.663 | 13.742 | — |
| Reserved | [CO](new/CO/README.md) | Short | 24 | 3 | 11.713 | 41.565 | 40.824 | 8.971 | — |
| Reserved | [CR](new/CR/README.md) | Short | 24 | 3 | 9.120 | 41.752 | 41.730 | 11.108 | — |
| Reserved | [D](new/D/README.md) | Single | 8,192 | 1 | 9.004 | 44.952 | — | 8.183 | — |
| Reserved | [G](new/G/README.md) | Single | 8,192 | 1 | 12.678 | 44.721 | — | 9.583 | — |
| Reserved | [R](new/R/README.md) | Single | 8,192 | 1 | 9.453 | 43.418 | — | 12.136 | — |
| Reserved | [V](new/V/README.md) | Single | 8,192 | 1 | 8.770 | 41.621 | — | 8.706 | — |
| Reserved | [AA](new/AA/README.md) | Single | 8,192 | 1 | 11.291 | 44.834 | — | 10.264 | — |
| Reserved | [AE](new/AE/README.md) | Single | 8,192 | 1 | 9.083 | 47.716 | — | 12.762 | — |
| Reserved | [AM](new/AM/README.md) | Single | 8,192 | 1 | 10.640 | 44.083 | — | 9.753 | — |
| Reserved | [AN](new/AN/README.md) | Single | 8,192 | 1 | 10.327 | 43.514 | — | 11.167 | — |
| Reserved | [AS](new/AS/README.md) | Single | 8,192 | 1 | 12.481 | 43.759 | — | 11.299 | — |
| Reserved | [AY](new/AY/README.md) | Single | 8,192 | 1 | 10.361 | 43.606 | — | 11.714 | — |
| Reserved | [BD](new/BD/README.md) | Single | 8,192 | 1 | 11.189 | 45.538 | — | 9.952 | — |
| Reserved | [BH](new/BH/README.md) | Single | 8,192 | 1 | 8.746 | 40.494 | — | 8.838 | — |
| Reserved | [BJ](new/BJ/README.md) | Single | 8,192 | 1 | 11.430 | 46.439 | — | 14.126 | — |
| Reserved | [BO](new/BO/README.md) | Single | 8,192 | 1 | 8.777 | 39.087 | — | 7.887 | — |
| Reserved | [BP](new/BP/README.md) | Single | 8,192 | 1 | 10.521 | 44.697 | — | 11.006 | — |
| Reserved | [BQ](new/BQ/README.md) | Single | 8,192 | 1 | 9.759 | 46.975 | — | 10.255 | — |
| Reserved | [BT](new/BT/README.md) | Single | 8,192 | 1 | 10.474 | 47.830 | — | 9.059 | — |
| Reserved | [BU](new/BU/README.md) | Single | 8,192 | 1 | 12.878 | 49.438 | — | 11.499 | — |
| Reserved | [BW](new/BW/README.md) | Single | 8,192 | 1 | 10.255 | 44.733 | — | 11.095 | — |
| Reserved | [BY](new/BY/README.md) | Single | 8,192 | 1 | 10.218 | 42.878 | — | 9.351 | — |
| Reserved | [CI](new/CI/README.md) | Single | 8,192 | 1 | 9.593 | 42.255 | — | 10.662 | — |
| Reserved | [CJ](new/CJ/README.md) | Single | 8,192 | 1 | 10.288 | 44.633 | — | 8.763 | — |
| Reserved | [CO](new/CO/README.md) | Single | 8,192 | 1 | 12.509 | 43.586 | — | 10.653 | — |
| Reserved | [CR](new/CR/README.md) | Single | 8,192 | 1 | 11.553 | 45.182 | — | 10.123 | — |
| Reserved | [D](new/D/README.md) | Large | 4,096 | 128 | 12.009 | 46.616 | 82.475 | 11.241 | — |
| Reserved | [G](new/G/README.md) | Large | 4,096 | 128 | 8.651 | 50.539 | 83.247 | 13.760 | — |
| Reserved | [R](new/R/README.md) | Large | 4,096 | 128 | 13.530 | 45.411 | 95.866 | 13.319 | — |
| Reserved | [V](new/V/README.md) | Large | 4,096 | 128 | 16.755 | 46.806 | 81.110 | 12.470 | — |
| Reserved | [AA](new/AA/README.md) | Large | 4,096 | 128 | 13.209 | 49.829 | 93.154 | 14.911 | — |
| Reserved | [AE](new/AE/README.md) | Large | 4,096 | 128 | 14.104 | 45.177 | 84.502 | 18.596 | — |
| Reserved | [AM](new/AM/README.md) | Large | 4,096 | 128 | 19.900 | 47.628 | 87.719 | 16.887 | — |
| Reserved | [AN](new/AN/README.md) | Large | 4,096 | 128 | 8.698 | 36.389 | 78.733 | 9.427 | — |
| Reserved | [AS](new/AS/README.md) | Large | 4,096 | 128 | 14.968 | 49.491 | 90.007 | 10.741 | — |
| Reserved | [AY](new/AY/README.md) | Large | 4,096 | 128 | 13.389 | 46.994 | 81.122 | 10.689 | — |
| Reserved | [BD](new/BD/README.md) | Large | 4,096 | 128 | 14.624 | 52.524 | 83.382 | 15.066 | — |
| Reserved | [BH](new/BH/README.md) | Large | 4,096 | 128 | 16.598 | 43.328 | 97.369 | 14.154 | — |
| Reserved | [BJ](new/BJ/README.md) | Large | 4,096 | 128 | 8.435 | 41.833 | 87.881 | 13.747 | — |
| Reserved | [BO](new/BO/README.md) | Large | 4,096 | 128 | 10.645 | 48.480 | 84.292 | 13.483 | — |
| Reserved | [BP](new/BP/README.md) | Large | 4,096 | 128 | 12.921 | 50.313 | 83.593 | 14.245 | — |
| Reserved | [BQ](new/BQ/README.md) | Large | 4,096 | 128 | 10.744 | 46.829 | 84.104 | 12.431 | — |
| Reserved | [BT](new/BT/README.md) | Large | 4,096 | 128 | 17.446 | 54.541 | 92.660 | 14.191 | — |
| Reserved | [BU](new/BU/README.md) | Large | 4,096 | 128 | 11.946 | 46.724 | 81.983 | 14.355 | — |
| Reserved | [BW](new/BW/README.md) | Large | 4,096 | 128 | 13.363 | 45.299 | 86.850 | 9.709 | — |
| Reserved | [BY](new/BY/README.md) | Large | 4,096 | 128 | 11.201 | 45.536 | 89.832 | 11.502 | — |
| Reserved | [CI](new/CI/README.md) | Large | 4,096 | 128 | 12.917 | 48.574 | 85.501 | 14.710 | — |
| Reserved | [CJ](new/CJ/README.md) | Large | 4,096 | 128 | 13.756 | 42.361 | 82.661 | 12.862 | — |
| Reserved | [CO](new/CO/README.md) | Large | 4,096 | 128 | 11.457 | 45.691 | 74.641 | 13.941 | — |
| Reserved | [CR](new/CR/README.md) | Large | 4,096 | 128 | 13.640 | 48.524 | 82.298 | 14.197 | — |
| Reserved | [D](new/D/README.md) | Batch | 8,192 | 1,024 | 10.899 | 43.872 | — | 12.354 | — |
| Reserved | [G](new/G/README.md) | Batch | 8,192 | 1,024 | 9.576 | 43.649 | — | 9.565 | — |
| Reserved | [R](new/R/README.md) | Batch | 8,192 | 1,024 | 13.359 | 48.200 | — | 13.863 | — |
| Reserved | [V](new/V/README.md) | Batch | 8,192 | 1,024 | 10.652 | 44.061 | — | 10.857 | — |
| Reserved | [AA](new/AA/README.md) | Batch | 8,192 | 1,024 | 10.634 | 48.808 | — | 10.731 | — |
| Reserved | [AE](new/AE/README.md) | Batch | 8,192 | 1,024 | 15.430 | 45.538 | — | 14.968 | — |
| Reserved | [AM](new/AM/README.md) | Batch | 8,192 | 1,024 | 8.923 | 47.487 | — | 10.122 | — |
| Reserved | [AN](new/AN/README.md) | Batch | 8,192 | 1,024 | 11.438 | 48.248 | — | 10.947 | — |
| Reserved | [AS](new/AS/README.md) | Batch | 8,192 | 1,024 | 9.996 | 44.230 | — | 10.844 | — |
| Reserved | [AY](new/AY/README.md) | Batch | 8,192 | 1,024 | 11.268 | 44.981 | — | 10.711 | — |
| Reserved | [BD](new/BD/README.md) | Batch | 8,192 | 1,024 | 11.509 | 47.016 | — | 10.712 | — |
| Reserved | [BH](new/BH/README.md) | Batch | 8,192 | 1,024 | 9.426 | 43.952 | — | 9.640 | — |
| Reserved | [BJ](new/BJ/README.md) | Batch | 8,192 | 1,024 | 12.502 | 52.163 | — | 10.694 | — |
| Reserved | [BO](new/BO/README.md) | Batch | 8,192 | 1,024 | 12.220 | 48.352 | — | 10.633 | — |
| Reserved | [BP](new/BP/README.md) | Batch | 8,192 | 1,024 | 10.910 | 47.228 | — | 10.480 | — |
| Reserved | [BQ](new/BQ/README.md) | Batch | 8,192 | 1,024 | 12.332 | 48.228 | — | 13.902 | — |
| Reserved | [BT](new/BT/README.md) | Batch | 8,192 | 1,024 | 17.594 | 61.034 | — | 17.034 | — |
| Reserved | [BU](new/BU/README.md) | Batch | 8,192 | 1,024 | 13.617 | 45.848 | — | 12.211 | — |
| Reserved | [BW](new/BW/README.md) | Batch | 8,192 | 1,024 | 8.976 | 42.826 | — | 9.014 | — |
| Reserved | [BY](new/BY/README.md) | Batch | 8,192 | 1,024 | 12.714 | 48.114 | — | 11.085 | — |
| Reserved | [CI](new/CI/README.md) | Batch | 8,192 | 1,024 | 13.454 | 45.828 | — | 12.308 | — |
| Reserved | [CJ](new/CJ/README.md) | Batch | 8,192 | 1,024 | 12.829 | 49.595 | — | 12.218 | — |
| Reserved | [CO](new/CO/README.md) | Batch | 8,192 | 1,024 | 11.867 | 46.397 | — | 10.173 | — |
| Reserved | [CR](new/CR/README.md) | Batch | 8,192 | 1,024 | 9.215 | 46.785 | — | 11.543 | — |
| Familiar | [D](../workflow-steps/applications/D/README.md) | Short | 24 | 3 | 10.685 | 41.805 | 46.490 | 9.541 | 9.639 |
| Familiar | [G](../workflow-steps/applications/G/README.md) | Short | 24 | 3 | 9.740 | 45.577 | 44.790 | 10.111 | 10.395 |
| Familiar | [R](../workflow-steps/applications/R/README.md) | Short | 24 | 3 | 13.800 | 47.592 | 42.995 | 10.481 | 13.747 |
| Familiar | [V](../workflow-steps/applications/V/README.md) | Short | 24 | 3 | 9.910 | 42.934 | 42.698 | 10.151 | 8.485 |
| Familiar | [AA](../workflow-steps/applications/AA/README.md) | Short | 24 | 3 | 9.447 | 41.214 | 42.117 | 10.040 | 9.438 |
| Familiar | [AE](../workflow-steps/applications/AE/README.md) | Short | 24 | 3 | 9.958 | 44.003 | 41.493 | 10.686 | 9.799 |
| Familiar | [AM](../workflow-steps/applications/AM/README.md) | Short | 24 | 3 | 9.078 | 42.918 | 45.256 | 9.595 | 10.435 |
| Familiar | [AN](../workflow-steps/applications/AN/README.md) | Short | 24 | 3 | 8.946 | 40.721 | 39.332 | 9.681 | 9.336 |
| Familiar | [AS](../workflow-steps/applications/AS/README.md) | Short | 24 | 3 | 14.238 | 41.134 | 42.968 | 8.455 | 11.749 |
| Familiar | [AY](../workflow-steps/applications/AY/README.md) | Short | 24 | 3 | 9.614 | 43.904 | 41.553 | 8.127 | 10.745 |
| Familiar | [BD](../workflow-steps/applications/BD/README.md) | Short | 24 | 3 | 7.818 | 39.726 | 40.786 | 8.857 | 8.490 |
| Familiar | [BH](../workflow-steps/applications/BH/README.md) | Short | 24 | 3 | 9.629 | 41.526 | 39.792 | 10.448 | 12.581 |
| Familiar | [BJ](../workflow-steps/applications/BJ/README.md) | Short | 24 | 3 | 10.925 | 43.503 | 37.533 | 9.778 | 9.636 |
| Familiar | [BO](../workflow-steps/applications/BO/README.md) | Short | 24 | 3 | 8.478 | 36.283 | 38.217 | 8.752 | 8.626 |
| Familiar | [BP](../workflow-steps/applications/BP/README.md) | Short | 24 | 3 | 10.149 | 49.965 | 46.550 | 9.654 | 9.975 |
| Familiar | [BQ](../workflow-steps/applications/BQ/README.md) | Short | 24 | 3 | 12.910 | 45.036 | 44.783 | 8.696 | 9.127 |
| Familiar | [BT](../workflow-steps/applications/BT/README.md) | Short | 24 | 3 | 8.307 | 39.373 | 39.550 | 9.048 | 8.450 |
| Familiar | [BU](../workflow-steps/applications/BU/README.md) | Short | 24 | 3 | 11.914 | 43.315 | 42.821 | 14.929 | 14.252 |
| Familiar | [BW](../workflow-steps/applications/BW/README.md) | Short | 24 | 3 | 10.485 | 39.459 | 44.269 | 9.409 | 9.443 |
| Familiar | [BY](../workflow-steps/applications/BY/README.md) | Short | 24 | 3 | 9.149 | 44.249 | 44.330 | 10.717 | 11.354 |
| Familiar | [CI](../workflow-steps/applications/CI/README.md) | Short | 24 | 3 | 11.132 | 43.589 | 44.464 | 10.023 | 9.541 |
| Familiar | [CJ](../workflow-steps/applications/CJ/README.md) | Short | 24 | 3 | 8.636 | 43.183 | 43.461 | 10.423 | 11.096 |
| Familiar | [CO](../workflow-steps/applications/CO/README.md) | Short | 24 | 3 | 10.674 | 40.745 | 44.151 | 9.689 | 9.950 |
| Familiar | [CR](../workflow-steps/applications/CR/README.md) | Short | 24 | 3 | 9.648 | 41.214 | 43.088 | 8.544 | 12.633 |
| Familiar | [D](../workflow-steps/applications/D/README.md) | Single | 8,192 | 1 | 8.575 | 41.938 | — | 8.726 | 9.165 |
| Familiar | [G](../workflow-steps/applications/G/README.md) | Single | 8,192 | 1 | 10.679 | 40.865 | — | 8.825 | 9.027 |
| Familiar | [R](../workflow-steps/applications/R/README.md) | Single | 8,192 | 1 | 10.768 | 46.721 | — | 11.225 | 10.929 |
| Familiar | [V](../workflow-steps/applications/V/README.md) | Single | 8,192 | 1 | 12.039 | 50.021 | — | 12.970 | 13.767 |
| Familiar | [AA](../workflow-steps/applications/AA/README.md) | Single | 8,192 | 1 | 9.977 | 46.540 | — | 9.991 | 10.992 |
| Familiar | [AE](../workflow-steps/applications/AE/README.md) | Single | 8,192 | 1 | 9.646 | 44.555 | — | 8.717 | 9.163 |
| Familiar | [AM](../workflow-steps/applications/AM/README.md) | Single | 8,192 | 1 | 8.094 | 42.126 | — | 9.199 | 9.029 |
| Familiar | [AN](../workflow-steps/applications/AN/README.md) | Single | 8,192 | 1 | 10.018 | 43.795 | — | 9.357 | 8.431 |
| Familiar | [AS](../workflow-steps/applications/AS/README.md) | Single | 8,192 | 1 | 11.439 | 44.126 | — | 13.939 | 9.549 |
| Familiar | [AY](../workflow-steps/applications/AY/README.md) | Single | 8,192 | 1 | 11.826 | 44.227 | — | 13.857 | 12.136 |
| Familiar | [BD](../workflow-steps/applications/BD/README.md) | Single | 8,192 | 1 | 9.548 | 46.087 | — | 10.905 | 9.827 |
| Familiar | [BH](../workflow-steps/applications/BH/README.md) | Single | 8,192 | 1 | 13.375 | 46.655 | — | 12.865 | 9.701 |
| Familiar | [BJ](../workflow-steps/applications/BJ/README.md) | Single | 8,192 | 1 | 9.801 | 42.158 | — | 10.811 | 9.696 |
| Familiar | [BO](../workflow-steps/applications/BO/README.md) | Single | 8,192 | 1 | 11.004 | 43.645 | — | 8.728 | 8.351 |
| Familiar | [BP](../workflow-steps/applications/BP/README.md) | Single | 8,192 | 1 | 9.714 | 43.807 | — | 12.085 | 11.694 |
| Familiar | [BQ](../workflow-steps/applications/BQ/README.md) | Single | 8,192 | 1 | 9.991 | 41.837 | — | 11.826 | 11.004 |
| Familiar | [BT](../workflow-steps/applications/BT/README.md) | Single | 8,192 | 1 | 12.328 | 43.997 | — | 8.131 | 11.485 |
| Familiar | [BU](../workflow-steps/applications/BU/README.md) | Single | 8,192 | 1 | 9.499 | 41.004 | — | 9.687 | 9.668 |
| Familiar | [BW](../workflow-steps/applications/BW/README.md) | Single | 8,192 | 1 | 9.187 | 42.031 | — | 9.677 | 8.517 |
| Familiar | [BY](../workflow-steps/applications/BY/README.md) | Single | 8,192 | 1 | 9.614 | 44.112 | — | 9.902 | 9.964 |
| Familiar | [CI](../workflow-steps/applications/CI/README.md) | Single | 8,192 | 1 | 10.321 | 45.669 | — | 10.577 | 9.798 |
| Familiar | [CJ](../workflow-steps/applications/CJ/README.md) | Single | 8,192 | 1 | 10.492 | 44.450 | — | 10.797 | 12.017 |
| Familiar | [CO](../workflow-steps/applications/CO/README.md) | Single | 8,192 | 1 | 9.125 | 41.200 | — | 8.878 | 9.390 |
| Familiar | [CR](../workflow-steps/applications/CR/README.md) | Single | 8,192 | 1 | 9.050 | 42.514 | — | 8.995 | 8.352 |
| Familiar | [D](../workflow-steps/applications/D/README.md) | Large | 4,096 | 128 | 15.128 | 56.957 | 76.991 | 14.055 | 13.556 |
| Familiar | [G](../workflow-steps/applications/G/README.md) | Large | 4,096 | 128 | 11.694 | 45.064 | 81.918 | 11.993 | 12.443 |
| Familiar | [R](../workflow-steps/applications/R/README.md) | Large | 4,096 | 128 | 13.068 | 52.250 | 78.607 | 12.283 | 11.870 |
| Familiar | [V](../workflow-steps/applications/V/README.md) | Large | 4,096 | 128 | 17.504 | 44.367 | 79.026 | 9.926 | 12.907 |
| Familiar | [AA](../workflow-steps/applications/AA/README.md) | Large | 4,096 | 128 | 8.539 | 38.269 | 86.440 | 9.006 | 9.020 |
| Familiar | [AE](../workflow-steps/applications/AE/README.md) | Large | 4,096 | 128 | 12.743 | 53.013 | 78.013 | 13.487 | 10.252 |
| Familiar | [AM](../workflow-steps/applications/AM/README.md) | Large | 4,096 | 128 | 9.187 | 46.583 | 83.789 | 14.099 | 13.848 |
| Familiar | [AN](../workflow-steps/applications/AN/README.md) | Large | 4,096 | 128 | 14.028 | 47.693 | 81.049 | 12.039 | 14.466 |
| Familiar | [AS](../workflow-steps/applications/AS/README.md) | Large | 4,096 | 128 | 10.851 | 45.783 | 85.410 | 11.316 | 12.378 |
| Familiar | [AY](../workflow-steps/applications/AY/README.md) | Large | 4,096 | 128 | 11.746 | 44.247 | 86.495 | 11.638 | 10.043 |
| Familiar | [BD](../workflow-steps/applications/BD/README.md) | Large | 4,096 | 128 | 9.898 | 48.795 | 84.812 | 11.746 | 9.799 |
| Familiar | [BH](../workflow-steps/applications/BH/README.md) | Large | 4,096 | 128 | 10.870 | 44.680 | 82.044 | 13.146 | 14.748 |
| Familiar | [BJ](../workflow-steps/applications/BJ/README.md) | Large | 4,096 | 128 | 11.408 | 47.486 | 84.894 | 13.854 | 13.371 |
| Familiar | [BO](../workflow-steps/applications/BO/README.md) | Large | 4,096 | 128 | 12.248 | 50.897 | 81.068 | 13.963 | 15.363 |
| Familiar | [BP](../workflow-steps/applications/BP/README.md) | Large | 4,096 | 128 | 14.388 | 48.271 | 86.816 | 14.411 | 12.714 |
| Familiar | [BQ](../workflow-steps/applications/BQ/README.md) | Large | 4,096 | 128 | 12.562 | 50.264 | 85.561 | 12.962 | 10.467 |
| Familiar | [BT](../workflow-steps/applications/BT/README.md) | Large | 4,096 | 128 | 11.842 | 49.657 | 80.149 | 13.305 | 19.553 |
| Familiar | [BU](../workflow-steps/applications/BU/README.md) | Large | 4,096 | 128 | 10.950 | 48.397 | 89.736 | 11.574 | 13.107 |
| Familiar | [BW](../workflow-steps/applications/BW/README.md) | Large | 4,096 | 128 | 9.934 | 45.022 | 95.530 | 11.172 | 9.841 |
| Familiar | [BY](../workflow-steps/applications/BY/README.md) | Large | 4,096 | 128 | 13.751 | 45.387 | 78.320 | 15.557 | 14.166 |
| Familiar | [CI](../workflow-steps/applications/CI/README.md) | Large | 4,096 | 128 | 10.774 | 51.234 | 85.595 | 10.092 | 11.462 |
| Familiar | [CJ](../workflow-steps/applications/CJ/README.md) | Large | 4,096 | 128 | 10.540 | 46.736 | 79.959 | 8.895 | 10.923 |
| Familiar | [CO](../workflow-steps/applications/CO/README.md) | Large | 4,096 | 128 | 8.927 | 47.212 | 84.838 | 9.991 | 11.498 |
| Familiar | [CR](../workflow-steps/applications/CR/README.md) | Large | 4,096 | 128 | 13.688 | 49.486 | 80.845 | 12.072 | 10.831 |
| Familiar | [D](../workflow-steps/applications/D/README.md) | Batch | 8,192 | 1,024 | 10.976 | 46.625 | — | 12.224 | 9.973 |
| Familiar | [G](../workflow-steps/applications/G/README.md) | Batch | 8,192 | 1,024 | 9.762 | 43.291 | — | 14.498 | 12.320 |
| Familiar | [R](../workflow-steps/applications/R/README.md) | Batch | 8,192 | 1,024 | 11.184 | 43.619 | — | 11.529 | 11.777 |
| Familiar | [V](../workflow-steps/applications/V/README.md) | Batch | 8,192 | 1,024 | 10.987 | 51.788 | — | 10.831 | 11.701 |
| Familiar | [AA](../workflow-steps/applications/AA/README.md) | Batch | 8,192 | 1,024 | 11.969 | 48.897 | — | 11.091 | 10.890 |
| Familiar | [AE](../workflow-steps/applications/AE/README.md) | Batch | 8,192 | 1,024 | 11.746 | 46.534 | — | 9.476 | 8.865 |
| Familiar | [AM](../workflow-steps/applications/AM/README.md) | Batch | 8,192 | 1,024 | 10.487 | 45.140 | — | 11.550 | 9.919 |
| Familiar | [AN](../workflow-steps/applications/AN/README.md) | Batch | 8,192 | 1,024 | 10.207 | 46.623 | — | 9.943 | 10.139 |
| Familiar | [AS](../workflow-steps/applications/AS/README.md) | Batch | 8,192 | 1,024 | 12.181 | 44.282 | — | 10.981 | 9.978 |
| Familiar | [AY](../workflow-steps/applications/AY/README.md) | Batch | 8,192 | 1,024 | 10.617 | 48.995 | — | 11.222 | 10.144 |
| Familiar | [BD](../workflow-steps/applications/BD/README.md) | Batch | 8,192 | 1,024 | 10.215 | 48.551 | — | 11.071 | 10.084 |
| Familiar | [BH](../workflow-steps/applications/BH/README.md) | Batch | 8,192 | 1,024 | 11.989 | 51.268 | — | 8.944 | 12.137 |
| Familiar | [BJ](../workflow-steps/applications/BJ/README.md) | Batch | 8,192 | 1,024 | 9.390 | 46.323 | — | 11.870 | 12.787 |
| Familiar | [BO](../workflow-steps/applications/BO/README.md) | Batch | 8,192 | 1,024 | 9.939 | 46.876 | — | 9.752 | 10.977 |
| Familiar | [BP](../workflow-steps/applications/BP/README.md) | Batch | 8,192 | 1,024 | 9.173 | 44.828 | — | 11.585 | 10.797 |
| Familiar | [BQ](../workflow-steps/applications/BQ/README.md) | Batch | 8,192 | 1,024 | 13.182 | 43.955 | — | 15.112 | 9.286 |
| Familiar | [BT](../workflow-steps/applications/BT/README.md) | Batch | 8,192 | 1,024 | 16.004 | 44.801 | — | 14.743 | 12.269 |
| Familiar | [BU](../workflow-steps/applications/BU/README.md) | Batch | 8,192 | 1,024 | 9.676 | 45.048 | — | 8.428 | 8.998 |
| Familiar | [BW](../workflow-steps/applications/BW/README.md) | Batch | 8,192 | 1,024 | 11.393 | 51.191 | — | 8.815 | 11.685 |
| Familiar | [BY](../workflow-steps/applications/BY/README.md) | Batch | 8,192 | 1,024 | 11.133 | 44.531 | — | 10.725 | 10.682 |
| Familiar | [CI](../workflow-steps/applications/CI/README.md) | Batch | 8,192 | 1,024 | 10.667 | 47.279 | — | 11.600 | 11.334 |
| Familiar | [CJ](../workflow-steps/applications/CJ/README.md) | Batch | 8,192 | 1,024 | 9.110 | 43.609 | — | 12.573 | 16.162 |
| Familiar | [CO](../workflow-steps/applications/CO/README.md) | Batch | 8,192 | 1,024 | 12.649 | 48.757 | — | 13.462 | 13.780 |
| Familiar | [CR](../workflow-steps/applications/CR/README.md) | Batch | 8,192 | 1,024 | 11.186 | 46.799 | — | 10.516 | 13.440 |
