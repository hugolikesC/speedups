# What remains after parsing and startup?

[Plan](PLAN.md) · [Public methods](../../../../docs/rounded.md) · [Observations](measurements) · [Replay](audit.py)

The checked source method met the joint target. At 200,000 positions, the application loops took 3,058.620× and 3,719.418× as long as the typed calculation and 239.838× and 296.107× as long as the source calculation in a running interpreter. In new processes the loops took 1.127× and 1.173× as long as the source method. Compare the eight-position rows before using either route for a short input.

Each row covers 24 applications. Times are means of per-application medians. Ratios divide the sum of loop medians by the sum for the named method. A value above one favors the method. No loop ran at 10¹⁵. The two passes used CPython 3.13 and 3.15 on one Apple Silicon Mac. Job and method orders reverse on pass two.

## One checked call

Start with the same parameter dictionary. Typed includes the application's conversion to coefficients. Source includes reading the expression. Each method computes the exact answer from scratch. Imports and parameter generation are outside the clock.

| Pass | Positions | Method | Loop µs | Method µs | Ratio | Wins | Ties | Losses | Low | High |
| ---: | ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | 8 | Typed | 1.155 | 2.052 | 0.563× | 2 | 0 | 22 | 0.363× | 1.105× |
| 1 | 8 | Source | 1.155 | 54.323 | 0.021× | 0 | 0 | 24 | 0.013× | 0.035× |
| 1 | 200,000 | Typed | 29,030.384 | 9.491 | 3,058.620× | 24 | 0 | 0 | 1,385.632× | 7,974.285× |
| 1 | 200,000 | Source | 29,030.384 | 121.042 | 239.838× | 24 | 0 | 0 | 156.238× | 425.357× |
| 1 | 10¹⁵ | Typed | — | 4.828 | — | — | — | — | — | — |
| 1 | 10¹⁵ | Source | — | 61.674 | — | — | — | — | — | — |
| 2 | 8 | Typed | 1.078 | 1.946 | 0.554× | 2 | 0 | 22 | 0.328× | 1.121× |
| 2 | 8 | Source | 1.078 | 56.842 | 0.019× | 0 | 0 | 24 | 0.011× | 0.034× |
| 2 | 200,000 | Typed | 25,783.474 | 6.932 | 3,719.418× | 24 | 0 | 0 | 1,459.717× | 10,230.881× |
| 2 | 200,000 | Source | 25,783.474 | 87.075 | 296.107× | 24 | 0 | 0 | 161.933× | 663.617× |
| 2 | 10¹⁵ | Typed | — | 5.686 | — | — | — | — | — | — |
| 2 | 10¹⁵ | Source | — | 60.438 | — | — | — | — | — | — |

## One complete launch

Run each script from a new isolated interpreter with a private empty bytecode directory and writes disabled. Include launch, imports, reading a prepared JSON file, calculation, capture and exit. Exclude installation, preparing the files and checking the answer. Input files and executable code may still be cached by the OS.

| Pass | Positions | Method | Loop ms | Method ms | Ratio | Wins | Ties | Losses | Low | High |
| ---: | ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | 8 | Typed | 82.542 | 82.787 | 0.997× | 11 | 0 | 13 | 0.896× | 1.092× |
| 1 | 8 | Source | 82.542 | 97.454 | 0.847× | 0 | 0 | 24 | 0.779× | 0.941× |
| 1 | 200,000 | Typed | 116.642 | 87.165 | 1.338× | 24 | 0 | 0 | 1.075× | 1.822× |
| 1 | 200,000 | Source | 116.642 | 103.491 | 1.127× | 22 | 0 | 2 | 0.818× | 1.979× |
| 1 | 10¹⁵ | Typed | — | 82.566 | — | — | — | — | — | — |
| 1 | 10¹⁵ | Source | — | 98.347 | — | — | — | — | — | — |
| 2 | 8 | Typed | 84.584 | 88.221 | 0.959× | 5 | 0 | 19 | 0.803× | 1.088× |
| 2 | 8 | Source | 84.584 | 95.194 | 0.889× | 0 | 0 | 24 | 0.805× | 0.960× |
| 2 | 200,000 | Typed | 111.035 | 86.619 | 1.282× | 24 | 0 | 0 | 1.115× | 1.487× |
| 2 | 200,000 | Source | 111.035 | 94.623 | 1.173× | 22 | 0 | 2 | 0.907× | 1.363× |
| 2 | 10¹⁵ | Typed | — | 85.906 | — | — | — | — | — | — |
| 2 | 10¹⁵ | Source | — | 93.020 | — | — | — | — | — | — |

## Individual ratios for each call

Each entry gives pass one and pass two. Both use the application loop as the control.

| Application | Typed 8 | Source 8 | Typed 200,000 | Source 200,000 |
| --- | ---: | ---: | ---: | ---: |
| [D](../forms/D/workload.py) | 0.509× / 0.590× | 0.015× / 0.016× | 4,692.134× / 4,071.781× | 194.105× / 229.531× |
| [G](../forms/G/workload.py) | 0.595× / 0.611× | 0.024× / 0.022× | 2,443.125× / 4,600.053× | 192.829× / 351.244× |
| [R](../forms/R/workload.py) | 0.441× / 0.462× | 0.021× / 0.022× | 2,936.396× / 5,067.056× | 198.144× / 401.351× |
| [V](../forms/V/workload.py) | 0.512× / 0.571× | 0.023× / 0.023× | 6,100.880× / 2,278.767× | 222.750× / 246.198× |
| [AA](../forms/AA/workload.py) | 0.501× / 0.556× | 0.021× / 0.020× | 2,513.470× / 2,984.073× | 160.721× / 384.410× |
| [AE](../forms/AE/workload.py) | 0.524× / 0.472× | 0.025× / 0.021× | 2,750.741× / 1,459.717× | 226.663× / 166.712× |
| [AM](../forms/AM/workload.py) | 0.492× / 0.491× | 0.023× / 0.023× | 5,037.211× / 6,400.856× | 425.357× / 382.249× |
| [AN](../forms/AN/workload.py) | 0.372× / 0.328× | 0.025× / 0.021× | 2,094.542× / 3,578.800× | 268.730× / 496.644× |
| [AS](../forms/AS/workload.py) | 0.755× / 0.645× | 0.021× / 0.015× | 5,432.319× / 2,707.284× | 193.433× / 184.911× |
| [AY](../forms/AY/workload.py) | 0.500× / 0.595× | 0.014× / 0.015× | 2,254.242× / 5,709.833× | 162.079× / 314.266× |
| [BD](../forms/BD/workload.py) | 1.105× / 1.031× | 0.034× / 0.032× | 4,760.915× / 8,886.141× | 379.976× / 300.202× |
| [BH](../forms/BH/workload.py) | 0.412× / 0.388× | 0.025× / 0.020× | 2,032.715× / 3,067.952× | 224.423× / 244.988× |
| [BJ](../forms/BJ/workload.py) | 0.619× / 0.611× | 0.019× / 0.018× | 7,752.773× / 5,071.555× | 334.869× / 269.222× |
| [BO](../forms/BO/workload.py) | 1.054× / 1.121× | 0.035× / 0.034× | 7,974.285× / 10,230.881× | 348.882× / 663.617× |
| [BP](../forms/BP/workload.py) | 0.407× / 0.460× | 0.015× / 0.015× | 4,174.600× / 1,699.268× | 156.238× / 161.933× |
| [BQ](../forms/BQ/workload.py) | 0.363× / 0.349× | 0.023× / 0.020× | 1,385.632× / 2,176.487× | 298.546× / 314.158× |
| [BT](../forms/BT/workload.py) | 0.527× / 0.535× | 0.021× / 0.020× | 2,431.005× / 2,458.996× | 260.390× / 233.581× |
| [BU](../forms/BU/workload.py) | 0.702× / 0.419× | 0.023× / 0.011× | 2,406.815× / 6,059.894× | 216.530× / 311.045× |
| [BW](../forms/BW/workload.py) | 0.369× / 0.408× | 0.017× / 0.015× | 1,631.658× / 1,896.918× | 167.084× / 212.371× |
| [BY](../forms/BY/workload.py) | 0.523× / 0.711× | 0.013× / 0.015× | 1,701.449× / 4,393.208× | 217.269× / 349.128× |
| [CI](../forms/CI/workload.py) | 0.912× / 0.946× | 0.019× / 0.015× | 4,290.882× / 7,569.490× | 248.244× / 442.489× |
| [CJ](../forms/CJ/workload.py) | 0.640× / 0.681× | 0.027× / 0.028× | 7,224.590× / 4,146.796× | 320.422× / 346.233× |
| [CO](../forms/CO/workload.py) | 0.469× / 0.486× | 0.017× / 0.017× | 2,462.512× / 3,193.395× | 271.345× / 274.475× |
| [CR](../forms/CR/workload.py) | 0.863× / 0.788× | 0.029× / 0.024× | 3,759.646× / 9,370.803× | 272.944× / 434.932× |

## Individual ratios for each launch

Each entry gives pass one and pass two. Both use the application loop as the control.

| Application | Typed 8 | Source 8 | Typed 200,000 | Source 200,000 |
| --- | ---: | ---: | ---: | ---: |
| [D](../forms/D/workload.py) | 0.958× / 0.959× | 0.880× / 0.918× | 1.277× / 1.215× | 1.080× / 1.092× |
| [G](../forms/G/workload.py) | 0.993× / 0.927× | 0.870× / 0.836× | 1.140× / 1.268× | 0.818× / 1.126× |
| [R](../forms/R/workload.py) | 0.981× / 0.945× | 0.794× / 0.840× | 1.241× / 1.202× | 1.049× / 1.060× |
| [V](../forms/V/workload.py) | 1.071× / 0.803× | 0.809× / 0.860× | 1.171× / 1.219× | 1.021× / 1.158× |
| [AA](../forms/AA/workload.py) | 0.947× / 0.981× | 0.809× / 0.940× | 1.134× / 1.185× | 1.031× / 1.121× |
| [AE](../forms/AE/workload.py) | 0.896× / 0.980× | 0.819× / 0.854× | 1.075× / 1.178× | 1.023× / 1.126× |
| [AM](../forms/AM/workload.py) | 0.956× / 0.979× | 0.779× / 0.878× | 1.537× / 1.331× | 1.172× / 1.235× |
| [AN](../forms/AN/workload.py) | 1.047× / 1.004× | 0.857× / 0.934× | 1.335× / 1.241× | 0.972× / 1.155× |
| [AS](../forms/AS/workload.py) | 0.974× / 0.932× | 0.798× / 0.874× | 1.203× / 1.266× | 1.033× / 1.177× |
| [AY](../forms/AY/workload.py) | 1.003× / 0.887× | 0.920× / 0.814× | 1.445× / 1.237× | 1.184× / 1.134× |
| [BD](../forms/BD/workload.py) | 1.042× / 1.088× | 0.901× / 0.941× | 1.520× / 1.459× | 1.298× / 1.363× |
| [BH](../forms/BH/workload.py) | 1.006× / 0.901× | 0.822× / 0.864× | 1.521× / 1.342× | 1.136× / 1.252× |
| [BJ](../forms/BJ/workload.py) | 0.979× / 0.962× | 0.804× / 0.875× | 1.172× / 1.232× | 1.044× / 1.094× |
| [BO](../forms/BO/workload.py) | 0.979× / 0.989× | 0.840× / 0.920× | 1.391× / 1.487× | 1.237× / 1.333× |
| [BP](../forms/BP/workload.py) | 0.980× / 0.911× | 0.834× / 0.896× | 1.303× / 1.181× | 1.083× / 0.907× |
| [BQ](../forms/BQ/workload.py) | 1.092× / 0.959× | 0.814× / 0.851× | 1.340× / 1.225× | 1.083× / 1.222× |
| [BT](../forms/BT/workload.py) | 1.026× / 0.997× | 0.842× / 0.956× | 1.249× / 1.452× | 1.143× / 1.231× |
| [BU](../forms/BU/workload.py) | 0.936× / 0.916× | 0.829× / 0.885× | 1.359× / 1.347× | 1.144× / 1.232× |
| [BW](../forms/BW/workload.py) | 1.087× / 1.044× | 0.916× / 0.960× | 1.226× / 1.115× | 1.075× / 0.976× |
| [BY](../forms/BY/workload.py) | 1.045× / 0.959× | 0.941× / 0.928× | 1.822× / 1.275× | 1.979× / 1.313× |
| [CI](../forms/CI/workload.py) | 1.007× / 1.005× | 0.874× / 0.939× | 1.371× / 1.309× | 1.143× / 1.232× |
| [CJ](../forms/CJ/workload.py) | 0.989× / 0.928× | 0.838× / 0.869× | 1.561× / 1.407× | 1.231× / 1.307× |
| [CO](../forms/CO/workload.py) | 1.012× / 0.973× | 0.853× / 0.905× | 1.494× / 1.375× | 1.249× / 1.222× |
| [CR](../forms/CR/workload.py) | 0.955× / 1.003× | 0.919× / 0.805× | 1.210× / 1.246× | 1.057× / 1.200× |

All 3,456 in-process observations and 1,152 fresh interpreter launches matched the exact answer. Stored fingerprints bind each job to its parameter bytes, expected result and generated scripts. The [study against tailored solvers](../RESULTS.md) uses different inputs and starts after converting the parameters.
