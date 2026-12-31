# One public update command including Python startup

[Design](COMMANDS.md) · [In-memory call](RESULTS.md) · [Audit](audit_launch.py) · [Pass one](measurements/shift-1.jsonl) · [Pass two](measurements/shift-2.jsonl)

At two million updates the literal commands took 4.858× and 4.185× the time of the installed command for 24 previously reserved workloads with new seeds. The public method won 24 and 24 of the 24 comparisons. At 200,000 updates the corresponding ratios were 1.374× and 1.256×, and at twelve updates they were 0.985× and 0.940×. These measurements illustrate how the cost of starting a fresh process changes the answer.

All 6,240 commands returned the expected state and exited without errors. Each ran one calculation using the [0.25.0 environment](https://github.com/hugolikesC/speedups/releases/tag/v0.25.0). Pass one ran on CPython 3.13.18 and pass two on 3.15.3 on one Apple Silicon Mac, with the entire job and command order reversed. Each median uses five launches. The input is a prepared JSON file. The timer includes imports, making tuples, public validation, calculation, writing the result and process exit. Preparation, installation and checking the reply are excluded. The operating system may retain file pages and bytecode.

A uses the installed checked accelerator. D runs the corresponding direct loop. M uses the dense matrix strategy in the same package. X is the application-specific shortcut on familiar workloads. We did not time a literal loop at a quadrillion ticks. These are new inputs to previously studied problems, on the same hardware.

## Sums of job medians

Each row compares A with one rival for 24 jobs. A ratio above one favors A. The last column requires the twofold target in both passes with no individual loss over ten percent. The per-job ratios can reveal a cost hidden by the sums.

| Pass | Workloads | Ticks | Rival | A total ms | Rival total ms | Ratio | A wins | Ties | Losses | Min | Max | Both pass |
| ---: | --- | ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| 1 | Previously reserved | 12 | D | 1085.857 | 1069.372 | 0.985× | 9 | 0 | 15 | 0.879× | 1.123× | no |
| 1 | Previously reserved | 12 | M | 1085.857 | 1110.755 | 1.023× | 14 | 0 | 10 | 0.897× | 1.138× | no |
| 1 | Previously reserved | 200,000 | D | 1175.175 | 1614.461 | 1.374× | 24 | 0 | 0 | 1.151× | 1.675× | no |
| 1 | Previously reserved | 200,000 | M | 1175.175 | 1185.701 | 1.009× | 12 | 0 | 12 | 0.913× | 1.183× | no |
| 1 | Previously reserved | 2,000,000 | D | 1270.421 | 6171.400 | 4.858× | 24 | 0 | 0 | 2.795× | 6.668× | yes |
| 1 | Previously reserved | 2,000,000 | M | 1270.421 | 1299.842 | 1.023× | 15 | 0 | 9 | 0.801× | 1.274× | no |
| 1 | Previously reserved | 10¹⁵ | M | 1109.191 | 1131.696 | 1.020× | 16 | 0 | 8 | 0.941× | 1.132× | no |
| 1 | Familiar | 12 | D | 1088.667 | 1056.463 | 0.970× | 8 | 0 | 16 | 0.825× | 1.079× | no |
| 1 | Familiar | 12 | M | 1088.667 | 1101.404 | 1.012× | 13 | 0 | 11 | 0.895× | 1.199× | no |
| 1 | Familiar | 12 | X | 1088.667 | 1067.620 | 0.981× | 9 | 0 | 15 | 0.877× | 1.111× | no |
| 1 | Familiar | 200,000 | D | 1146.579 | 1548.633 | 1.351× | 23 | 0 | 1 | 0.994× | 2.241× | no |
| 1 | Familiar | 200,000 | M | 1146.579 | 1145.836 | 0.999× | 16 | 0 | 8 | 0.760× | 1.087× | no |
| 1 | Familiar | 200,000 | X | 1146.579 | 1118.621 | 0.976× | 9 | 0 | 15 | 0.852× | 1.227× | no |
| 1 | Familiar | 2,000,000 | D | 1215.619 | 5961.095 | 4.904× | 24 | 0 | 0 | 2.311× | 13.466× | yes |
| 1 | Familiar | 2,000,000 | M | 1215.619 | 1311.137 | 1.079× | 14 | 0 | 10 | 0.757× | 1.452× | no |
| 1 | Familiar | 2,000,000 | X | 1215.619 | 1233.173 | 1.014× | 12 | 0 | 12 | 0.827× | 1.212× | no |
| 1 | Familiar | 10¹⁵ | M | 1113.525 | 1149.241 | 1.032× | 18 | 0 | 6 | 0.864× | 1.188× | no |
| 1 | Familiar | 10¹⁵ | X | 1113.525 | 1101.306 | 0.989× | 9 | 0 | 15 | 0.880× | 1.130× | no |
| 2 | Previously reserved | 12 | D | 1089.392 | 1024.295 | 0.940× | 4 | 0 | 20 | 0.817× | 1.038× | no |
| 2 | Previously reserved | 12 | M | 1089.392 | 1073.978 | 0.986× | 11 | 0 | 13 | 0.774× | 1.178× | no |
| 2 | Previously reserved | 200,000 | D | 1154.119 | 1449.774 | 1.256× | 24 | 0 | 0 | 1.056× | 1.528× | no |
| 2 | Previously reserved | 200,000 | M | 1154.119 | 1115.180 | 0.966× | 9 | 0 | 15 | 0.774× | 1.193× | no |
| 2 | Previously reserved | 2,000,000 | D | 1258.698 | 5267.187 | 4.185× | 24 | 0 | 0 | 2.504× | 6.978× | yes |
| 2 | Previously reserved | 2,000,000 | M | 1258.698 | 1244.808 | 0.989× | 10 | 0 | 14 | 0.760× | 1.281× | no |
| 2 | Previously reserved | 10¹⁵ | M | 1067.730 | 1117.028 | 1.046× | 18 | 0 | 6 | 0.937× | 1.186× | no |
| 2 | Familiar | 12 | D | 1072.470 | 1046.582 | 0.976× | 9 | 0 | 15 | 0.815× | 1.091× | no |
| 2 | Familiar | 12 | M | 1072.470 | 1072.420 | 1.000× | 11 | 0 | 13 | 0.859× | 1.147× | no |
| 2 | Familiar | 12 | X | 1072.470 | 1054.204 | 0.983× | 9 | 0 | 15 | 0.864× | 1.131× | no |
| 2 | Familiar | 200,000 | D | 1115.794 | 1441.385 | 1.292× | 24 | 0 | 0 | 1.064× | 1.953× | no |
| 2 | Familiar | 200,000 | M | 1115.794 | 1130.632 | 1.013× | 13 | 0 | 11 | 0.907× | 1.191× | no |
| 2 | Familiar | 200,000 | X | 1115.794 | 1074.335 | 0.963× | 8 | 0 | 16 | 0.784× | 1.080× | no |
| 2 | Familiar | 2,000,000 | D | 1197.321 | 5421.013 | 4.528× | 24 | 0 | 0 | 1.779× | 12.654× | yes |
| 2 | Familiar | 2,000,000 | M | 1197.321 | 1206.688 | 1.008× | 13 | 0 | 11 | 0.805× | 1.181× | no |
| 2 | Familiar | 2,000,000 | X | 1197.321 | 1171.228 | 0.978× | 10 | 0 | 14 | 0.719× | 1.223× | no |
| 2 | Familiar | 10¹⁵ | M | 1081.362 | 1111.528 | 1.028× | 15 | 0 | 9 | 0.944× | 1.270× | no |
| 2 | Familiar | 10¹⁵ | X | 1081.362 | 1036.010 | 0.958× | 6 | 0 | 18 | 0.877× | 1.027× | no |

## Installed sources

Both environments reported the same source fingerprints. The verifier checks matching metadata and reproduces the comparisons from the stored records.

* `__init__.py` has SHA-256 `484f66adafb7e35dec2cb479e04f5c93219398f1d4655672eed9063626bdf858`.
* `accelerator.py` has SHA-256 `11098013fb2b658d7c90a28f789423035656fa0075f4e5f7277616ba3aa5cde1`.
* `periodic.py` has SHA-256 `5ceba7b583079b3597c57917f858bc365a64e5b2ac767c2e69145890f95d7706`.

## Pass 1 per-job medians in milliseconds

| Set | Example | Ticks | Fields × period | A | D | M | X |
| --- | --- | ---: | --- | ---: | ---: | ---: | ---: |
| Familiar | [D](applications/D/README.md) | 12 | 6 × 5 | 46.654 | 44.180 | 45.236 | 45.337 |
| Familiar | [G](applications/G/README.md) | 12 | 4 × 4 | 45.095 | 45.456 | 45.798 | 43.777 |
| Familiar | [R](applications/R/README.md) | 12 | 6 × 8 | 44.814 | 41.946 | 53.726 | 40.306 |
| Familiar | [V](applications/V/README.md) | 12 | 7 × 5 | 44.853 | 40.002 | 45.976 | 41.516 |
| Familiar | [AA](applications/AA/README.md) | 12 | 7 × 7 | 44.630 | 43.871 | 43.908 | 43.406 |
| Familiar | [AE](applications/AE/README.md) | 12 | 8 × 8 | 42.090 | 42.953 | 46.023 | 46.767 |
| Familiar | [AM](applications/AM/README.md) | 12 | 6 × 3 | 52.230 | 48.298 | 46.770 | 49.042 |
| Familiar | [AN](applications/AN/README.md) | 12 | 5 × 8 | 42.294 | 44.479 | 45.538 | 45.716 |
| Familiar | [AS](applications/AS/README.md) | 12 | 7 × 5 | 47.407 | 46.475 | 45.356 | 46.005 |
| Familiar | [AY](applications/AY/README.md) | 12 | 6 × 8 | 50.438 | 41.616 | 47.136 | 44.256 |
| Familiar | [BD](applications/BD/README.md) | 12 | 8 × 9 | 44.522 | 43.326 | 48.549 | 45.731 |
| Familiar | [BH](applications/BH/README.md) | 12 | 8 × 4 | 42.597 | 41.084 | 43.761 | 43.435 |
| Familiar | [BJ](applications/BJ/README.md) | 12 | 6 × 7 | 45.989 | 44.549 | 47.400 | 44.802 |
| Familiar | [BO](applications/BO/README.md) | 12 | 6 × 4 | 47.628 | 45.303 | 45.768 | 47.250 |
| Familiar | [BP](applications/BP/README.md) | 12 | 7 × 3 | 48.886 | 43.962 | 45.199 | 44.650 |
| Familiar | [BQ](applications/BQ/README.md) | 12 | 5 × 6 | 47.421 | 47.450 | 48.558 | 43.460 |
| Familiar | [BT](applications/BT/README.md) | 12 | 5 × 10 | 41.457 | 42.141 | 46.256 | 42.081 |
| Familiar | [BU](applications/BU/README.md) | 12 | 8 × 5 | 44.377 | 47.529 | 44.931 | 42.116 |
| Familiar | [BW](applications/BW/README.md) | 12 | 7 × 6 | 44.660 | 41.799 | 45.432 | 44.804 |
| Familiar | [BY](applications/BY/README.md) | 12 | 6 × 3 | 42.800 | 44.592 | 41.825 | 44.540 |
| Familiar | [CI](applications/CI/README.md) | 12 | 6 × 5 | 42.091 | 45.411 | 45.701 | 43.785 |
| Familiar | [CJ](applications/CJ/README.md) | 12 | 3 × 8 | 46.350 | 45.003 | 45.081 | 45.526 |
| Familiar | [CO](applications/CO/README.md) | 12 | 4 × 2 | 45.512 | 43.121 | 43.780 | 45.144 |
| Familiar | [CR](applications/CR/README.md) | 12 | 7 × 4 | 43.872 | 41.920 | 43.696 | 44.166 |
| Familiar | [D](applications/D/README.md) | 200,000 | 6 × 5 | 42.974 | 56.414 | 46.421 | 45.457 |
| Familiar | [G](applications/G/README.md) | 200,000 | 4 × 4 | 48.947 | 64.232 | 46.683 | 48.983 |
| Familiar | [R](applications/R/README.md) | 200,000 | 6 × 8 | 43.400 | 49.765 | 46.440 | 42.388 |
| Familiar | [V](applications/V/README.md) | 200,000 | 7 × 5 | 48.696 | 86.010 | 46.522 | 49.287 |
| Familiar | [AA](applications/AA/README.md) | 200,000 | 7 × 7 | 41.820 | 69.546 | 45.387 | 45.189 |
| Familiar | [AE](applications/AE/README.md) | 200,000 | 8 × 8 | 43.773 | 50.793 | 44.405 | 41.930 |
| Familiar | [AM](applications/AM/README.md) | 200,000 | 6 × 3 | 49.268 | 57.816 | 52.136 | 44.474 |
| Familiar | [AN](applications/AN/README.md) | 200,000 | 5 × 8 | 59.549 | 59.175 | 45.255 | 50.728 |
| Familiar | [AS](applications/AS/README.md) | 200,000 | 7 × 5 | 45.272 | 60.445 | 48.173 | 44.276 |
| Familiar | [AY](applications/AY/README.md) | 200,000 | 6 × 8 | 47.070 | 61.853 | 51.155 | 49.466 |
| Familiar | [BD](applications/BD/README.md) | 200,000 | 8 × 9 | 50.100 | 112.255 | 50.545 | 43.440 |
| Familiar | [BH](applications/BH/README.md) | 200,000 | 8 × 4 | 52.167 | 67.341 | 52.387 | 47.144 |
| Familiar | [BJ](applications/BJ/README.md) | 200,000 | 6 × 7 | 48.607 | 67.360 | 46.868 | 48.538 |
| Familiar | [BO](applications/BO/README.md) | 200,000 | 6 × 4 | 43.277 | 54.941 | 44.925 | 40.616 |
| Familiar | [BP](applications/BP/README.md) | 200,000 | 7 × 3 | 47.810 | 70.159 | 51.819 | 51.965 |
| Familiar | [BQ](applications/BQ/README.md) | 200,000 | 5 × 6 | 52.571 | 74.740 | 51.337 | 48.691 |
| Familiar | [BT](applications/BT/README.md) | 200,000 | 5 × 10 | 46.267 | 57.227 | 44.641 | 43.950 |
| Familiar | [BU](applications/BU/README.md) | 200,000 | 8 × 5 | 51.661 | 66.943 | 43.297 | 45.916 |
| Familiar | [BW](applications/BW/README.md) | 200,000 | 7 × 6 | 48.639 | 68.458 | 48.570 | 45.351 |
| Familiar | [BY](applications/BY/README.md) | 200,000 | 6 × 3 | 46.621 | 58.147 | 46.815 | 42.805 |
| Familiar | [CI](applications/CI/README.md) | 200,000 | 6 × 5 | 45.717 | 63.644 | 47.393 | 56.075 |
| Familiar | [CJ](applications/CJ/README.md) | 200,000 | 3 × 8 | 48.130 | 57.193 | 48.285 | 47.056 |
| Familiar | [CO](applications/CO/README.md) | 200,000 | 4 × 2 | 41.510 | 58.173 | 42.540 | 42.012 |
| Familiar | [CR](applications/CR/README.md) | 200,000 | 7 × 4 | 52.732 | 56.002 | 53.835 | 52.884 |
| Familiar | [D](applications/D/README.md) | 2,000,000 | 6 × 5 | 51.246 | 176.118 | 45.622 | 56.108 |
| Familiar | [G](applications/G/README.md) | 2,000,000 | 4 × 4 | 51.339 | 263.056 | 62.924 | 48.961 |
| Familiar | [R](applications/R/README.md) | 2,000,000 | 6 × 8 | 48.690 | 112.510 | 57.559 | 43.634 |
| Familiar | [V](applications/V/README.md) | 2,000,000 | 7 × 5 | 49.957 | 471.340 | 60.550 | 49.281 |
| Familiar | [AA](applications/AA/README.md) | 2,000,000 | 7 × 7 | 48.639 | 284.027 | 65.374 | 45.487 |
| Familiar | [AE](applications/AE/README.md) | 2,000,000 | 8 × 8 | 47.777 | 128.410 | 56.869 | 49.981 |
| Familiar | [AM](applications/AM/README.md) | 2,000,000 | 6 × 3 | 48.463 | 138.552 | 48.409 | 54.893 |
| Familiar | [AN](applications/AN/README.md) | 2,000,000 | 5 × 8 | 52.207 | 201.761 | 49.421 | 48.936 |
| Familiar | [AS](applications/AS/README.md) | 2,000,000 | 7 × 5 | 56.359 | 229.852 | 55.184 | 65.755 |
| Familiar | [AY](applications/AY/README.md) | 2,000,000 | 6 × 8 | 44.818 | 204.079 | 65.065 | 51.589 |
| Familiar | [BD](applications/BD/README.md) | 2,000,000 | 8 × 9 | 52.208 | 703.055 | 48.256 | 53.203 |
| Familiar | [BH](applications/BH/README.md) | 2,000,000 | 8 × 4 | 50.253 | 277.415 | 55.359 | 56.256 |
| Familiar | [BJ](applications/BJ/README.md) | 2,000,000 | 6 × 7 | 53.637 | 234.239 | 53.115 | 48.475 |
| Familiar | [BO](applications/BO/README.md) | 2,000,000 | 6 × 4 | 47.819 | 185.356 | 60.425 | 57.962 |
| Familiar | [BP](applications/BP/README.md) | 2,000,000 | 7 × 3 | 55.365 | 235.854 | 52.781 | 58.941 |
| Familiar | [BQ](applications/BQ/README.md) | 2,000,000 | 5 × 6 | 51.045 | 335.896 | 55.294 | 55.383 |
| Familiar | [BT](applications/BT/README.md) | 2,000,000 | 5 × 10 | 48.653 | 172.967 | 54.567 | 47.306 |
| Familiar | [BU](applications/BU/README.md) | 2,000,000 | 8 × 5 | 43.527 | 296.894 | 48.756 | 47.382 |
| Familiar | [BW](applications/BW/README.md) | 2,000,000 | 7 × 6 | 53.551 | 295.280 | 51.147 | 47.627 |
| Familiar | [BY](applications/BY/README.md) | 2,000,000 | 6 × 3 | 44.558 | 200.799 | 50.169 | 46.189 |
| Familiar | [CI](applications/CI/README.md) | 2,000,000 | 6 × 5 | 62.701 | 242.439 | 47.469 | 51.849 |
| Familiar | [CJ](applications/CJ/README.md) | 2,000,000 | 3 × 8 | 50.896 | 154.902 | 50.907 | 49.235 |
| Familiar | [CO](applications/CO/README.md) | 2,000,000 | 4 × 2 | 52.971 | 241.563 | 52.802 | 52.134 |
| Familiar | [CR](applications/CR/README.md) | 2,000,000 | 7 × 4 | 48.942 | 174.733 | 63.113 | 46.605 |
| Familiar | [D](applications/D/README.md) | 10¹⁵ | 6 × 5 | 47.812 | — | 50.049 | 49.610 |
| Familiar | [G](applications/G/README.md) | 10¹⁵ | 4 × 4 | 51.731 | — | 49.666 | 46.372 |
| Familiar | [R](applications/R/README.md) | 10¹⁵ | 6 × 8 | 42.845 | — | 42.678 | 40.632 |
| Familiar | [V](applications/V/README.md) | 10¹⁵ | 7 × 5 | 42.010 | — | 42.313 | 41.270 |
| Familiar | [AA](applications/AA/README.md) | 10¹⁵ | 7 × 7 | 46.584 | — | 46.428 | 43.423 |
| Familiar | [AE](applications/AE/README.md) | 10¹⁵ | 8 × 8 | 44.711 | — | 53.106 | 49.813 |
| Familiar | [AM](applications/AM/README.md) | 10¹⁵ | 6 × 3 | 51.193 | — | 50.564 | 45.045 |
| Familiar | [AN](applications/AN/README.md) | 10¹⁵ | 5 × 8 | 46.609 | — | 49.409 | 46.089 |
| Familiar | [AS](applications/AS/README.md) | 10¹⁵ | 7 × 5 | 50.165 | — | 52.344 | 49.079 |
| Familiar | [AY](applications/AY/README.md) | 10¹⁵ | 6 × 8 | 42.174 | — | 42.411 | 40.832 |
| Familiar | [BD](applications/BD/README.md) | 10¹⁵ | 8 × 9 | 42.209 | — | 44.422 | 40.105 |
| Familiar | [BH](applications/BH/README.md) | 10¹⁵ | 8 × 4 | 44.498 | — | 47.241 | 48.891 |
| Familiar | [BJ](applications/BJ/README.md) | 10¹⁵ | 6 × 7 | 47.017 | — | 48.328 | 44.374 |
| Familiar | [BO](applications/BO/README.md) | 10¹⁵ | 6 × 4 | 45.968 | — | 49.347 | 44.432 |
| Familiar | [BP](applications/BP/README.md) | 10¹⁵ | 7 × 3 | 45.587 | — | 51.426 | 51.522 |
| Familiar | [BQ](applications/BQ/README.md) | 10¹⁵ | 5 × 6 | 48.530 | — | 49.638 | 49.775 |
| Familiar | [BT](applications/BT/README.md) | 10¹⁵ | 5 × 10 | 47.718 | — | 51.300 | 47.004 |
| Familiar | [BU](applications/BU/README.md) | 10¹⁵ | 8 × 5 | 47.250 | — | 46.865 | 48.360 |
| Familiar | [BW](applications/BW/README.md) | 10¹⁵ | 7 × 6 | 50.279 | — | 55.571 | 53.794 |
| Familiar | [BY](applications/BY/README.md) | 10¹⁵ | 6 × 3 | 41.899 | — | 42.243 | 42.135 |
| Familiar | [CI](applications/CI/README.md) | 10¹⁵ | 6 × 5 | 43.877 | — | 47.770 | 44.149 |
| Familiar | [CJ](applications/CJ/README.md) | 10¹⁵ | 3 × 8 | 52.166 | — | 45.088 | 49.374 |
| Familiar | [CO](applications/CO/README.md) | 10¹⁵ | 4 × 2 | 46.876 | — | 47.059 | 43.118 |
| Familiar | [CR](applications/CR/README.md) | 10¹⁵ | 7 × 4 | 43.817 | — | 43.975 | 42.107 |
| Previously reserved | [D](new/D/README.md) | 12 | 8 × 7 | 48.301 | 48.834 | 51.097 | — |
| Previously reserved | [G](new/G/README.md) | 12 | 6 × 8 | 45.306 | 47.935 | 51.556 | — |
| Previously reserved | [R](new/R/README.md) | 12 | 6 × 4 | 41.433 | 44.149 | 44.288 | — |
| Previously reserved | [V](new/V/README.md) | 12 | 5 × 9 | 44.172 | 41.677 | 45.685 | — |
| Previously reserved | [AA](new/AA/README.md) | 12 | 5 × 10 | 43.910 | 42.820 | 43.081 | — |
| Previously reserved | [AE](new/AE/README.md) | 12 | 7 × 10 | 45.451 | 39.961 | 43.093 | — |
| Previously reserved | [AM](new/AM/README.md) | 12 | 8 × 2 | 50.242 | 44.576 | 45.062 | — |
| Previously reserved | [AN](new/AN/README.md) | 12 | 5 × 7 | 42.422 | 47.623 | 47.737 | — |
| Previously reserved | [AS](new/AS/README.md) | 12 | 6 × 7 | 46.829 | 43.893 | 48.802 | — |
| Previously reserved | [AY](new/AY/README.md) | 12 | 8 × 6 | 46.036 | 44.124 | 50.238 | — |
| Previously reserved | [BD](new/BD/README.md) | 12 | 6 × 6 | 46.317 | 45.450 | 52.401 | — |
| Previously reserved | [BH](new/BH/README.md) | 12 | 5 × 7 | 43.112 | 45.110 | 45.525 | — |
| Previously reserved | [BJ](new/BJ/README.md) | 12 | 5 × 6 | 46.364 | 43.839 | 48.274 | — |
| Previously reserved | [BO](new/BO/README.md) | 12 | 6 × 4 | 39.449 | 37.423 | 41.486 | — |
| Previously reserved | [BP](new/BP/README.md) | 12 | 5 × 6 | 48.249 | 47.709 | 47.963 | — |
| Previously reserved | [BQ](new/BQ/README.md) | 12 | 7 × 9 | 47.749 | 44.110 | 44.906 | — |
| Previously reserved | [BT](new/BT/README.md) | 12 | 4 × 4 | 46.150 | 46.401 | 45.602 | — |
| Previously reserved | [BU](new/BU/README.md) | 12 | 8 × 7 | 44.713 | 42.822 | 43.674 | — |
| Previously reserved | [BW](new/BW/README.md) | 12 | 5 × 6 | 42.631 | 44.598 | 45.229 | — |
| Previously reserved | [BY](new/BY/README.md) | 12 | 6 × 5 | 42.729 | 46.754 | 43.966 | — |
| Previously reserved | [CI](new/CI/README.md) | 12 | 5 × 8 | 45.472 | 40.722 | 41.954 | — |
| Previously reserved | [CJ](new/CJ/README.md) | 12 | 4 × 10 | 47.750 | 45.416 | 46.269 | — |
| Previously reserved | [CO](new/CO/README.md) | 12 | 6 × 8 | 48.331 | 52.217 | 52.372 | — |
| Previously reserved | [CR](new/CR/README.md) | 12 | 5 × 4 | 42.737 | 41.210 | 40.495 | — |
| Previously reserved | [D](new/D/README.md) | 200,000 | 8 × 7 | 49.236 | 82.455 | 48.801 | — |
| Previously reserved | [G](new/G/README.md) | 200,000 | 6 × 8 | 49.473 | 63.456 | 52.052 | — |
| Previously reserved | [R](new/R/README.md) | 200,000 | 6 × 4 | 51.919 | 72.944 | 47.427 | — |
| Previously reserved | [V](new/V/README.md) | 200,000 | 5 × 9 | 51.725 | 68.122 | 49.207 | — |
| Previously reserved | [AA](new/AA/README.md) | 200,000 | 5 × 10 | 49.068 | 75.354 | 46.948 | — |
| Previously reserved | [AE](new/AE/README.md) | 200,000 | 7 × 10 | 49.011 | 75.865 | 52.081 | — |
| Previously reserved | [AM](new/AM/README.md) | 200,000 | 8 × 2 | 49.440 | 62.891 | 49.510 | — |
| Previously reserved | [AN](new/AN/README.md) | 200,000 | 5 × 7 | 52.128 | 66.925 | 51.883 | — |
| Previously reserved | [AS](new/AS/README.md) | 200,000 | 6 × 7 | 45.503 | 57.714 | 49.501 | — |
| Previously reserved | [AY](new/AY/README.md) | 200,000 | 8 × 6 | 50.289 | 67.349 | 50.829 | — |
| Previously reserved | [BD](new/BD/README.md) | 200,000 | 6 × 6 | 49.716 | 73.328 | 46.877 | — |
| Previously reserved | [BH](new/BH/README.md) | 200,000 | 5 × 7 | 49.843 | 64.113 | 48.379 | — |
| Previously reserved | [BJ](new/BJ/README.md) | 200,000 | 5 × 6 | 47.271 | 65.082 | 55.932 | — |
| Previously reserved | [BO](new/BO/README.md) | 200,000 | 6 × 4 | 45.379 | 60.353 | 44.099 | — |
| Previously reserved | [BP](new/BP/README.md) | 200,000 | 5 × 6 | 45.816 | 72.579 | 51.523 | — |
| Previously reserved | [BQ](new/BQ/README.md) | 200,000 | 7 × 9 | 50.001 | 79.087 | 51.851 | — |
| Previously reserved | [BT](new/BT/README.md) | 200,000 | 4 × 4 | 49.200 | 67.256 | 50.272 | — |
| Previously reserved | [BU](new/BU/README.md) | 200,000 | 8 × 7 | 49.138 | 68.371 | 49.667 | — |
| Previously reserved | [BW](new/BW/README.md) | 200,000 | 5 × 6 | 46.605 | 57.659 | 46.364 | — |
| Previously reserved | [BY](new/BY/README.md) | 200,000 | 6 × 5 | 45.073 | 69.494 | 44.520 | — |
| Previously reserved | [CI](new/CI/README.md) | 200,000 | 5 × 8 | 52.109 | 61.709 | 51.646 | — |
| Previously reserved | [CJ](new/CJ/README.md) | 200,000 | 4 × 10 | 53.717 | 61.835 | 50.259 | — |
| Previously reserved | [CO](new/CO/README.md) | 200,000 | 6 × 8 | 52.018 | 68.378 | 52.940 | — |
| Previously reserved | [CR](new/CR/README.md) | 200,000 | 5 × 4 | 41.497 | 52.144 | 43.135 | — |
| Previously reserved | [D](new/D/README.md) | 2,000,000 | 8 × 7 | 63.664 | 388.868 | 51.024 | — |
| Previously reserved | [G](new/G/README.md) | 2,000,000 | 6 × 8 | 55.857 | 208.895 | 51.023 | — |
| Previously reserved | [R](new/R/README.md) | 2,000,000 | 6 × 4 | 54.155 | 353.693 | 57.510 | — |
| Previously reserved | [V](new/V/README.md) | 2,000,000 | 5 × 9 | 50.361 | 275.260 | 58.783 | — |
| Previously reserved | [AA](new/AA/README.md) | 2,000,000 | 5 × 10 | 49.902 | 295.318 | 52.134 | — |
| Previously reserved | [AE](new/AE/README.md) | 2,000,000 | 7 × 10 | 56.264 | 305.562 | 55.470 | — |
| Previously reserved | [AM](new/AM/README.md) | 2,000,000 | 8 × 2 | 53.073 | 176.785 | 51.148 | — |
| Previously reserved | [AN](new/AN/README.md) | 2,000,000 | 5 × 7 | 50.922 | 339.564 | 53.679 | — |
| Previously reserved | [AS](new/AS/README.md) | 2,000,000 | 6 × 7 | 51.477 | 144.997 | 56.529 | — |
| Previously reserved | [AY](new/AY/README.md) | 2,000,000 | 8 × 6 | 53.469 | 216.494 | 57.524 | — |
| Previously reserved | [BD](new/BD/README.md) | 2,000,000 | 6 × 6 | 50.430 | 308.621 | 51.016 | — |
| Previously reserved | [BH](new/BH/README.md) | 2,000,000 | 5 × 7 | 49.528 | 198.476 | 54.259 | — |
| Previously reserved | [BJ](new/BJ/README.md) | 2,000,000 | 5 × 6 | 52.619 | 215.943 | 46.830 | — |
| Previously reserved | [BO](new/BO/README.md) | 2,000,000 | 6 × 4 | 53.047 | 221.482 | 55.193 | — |
| Previously reserved | [BP](new/BP/README.md) | 2,000,000 | 5 × 6 | 52.154 | 287.888 | 57.828 | — |
| Previously reserved | [BQ](new/BQ/README.md) | 2,000,000 | 7 × 9 | 56.527 | 349.536 | 57.698 | — |
| Previously reserved | [BT](new/BT/README.md) | 2,000,000 | 4 × 4 | 48.862 | 242.759 | 53.869 | — |
| Previously reserved | [BU](new/BU/README.md) | 2,000,000 | 8 × 7 | 54.429 | 266.645 | 51.957 | — |
| Previously reserved | [BW](new/BW/README.md) | 2,000,000 | 5 × 6 | 54.945 | 160.976 | 49.951 | — |
| Previously reserved | [BY](new/BY/README.md) | 2,000,000 | 6 × 5 | 54.539 | 311.409 | 52.532 | — |
| Previously reserved | [CI](new/CI/README.md) | 2,000,000 | 5 × 8 | 45.458 | 272.820 | 45.996 | — |
| Previously reserved | [CJ](new/CJ/README.md) | 2,000,000 | 4 × 10 | 48.825 | 223.194 | 62.226 | — |
| Previously reserved | [CO](new/CO/README.md) | 2,000,000 | 6 × 8 | 52.759 | 246.440 | 67.037 | — |
| Previously reserved | [CR](new/CR/README.md) | 2,000,000 | 5 × 4 | 57.155 | 159.777 | 48.628 | — |
| Previously reserved | [D](new/D/README.md) | 10¹⁵ | 8 × 7 | 50.462 | — | 57.147 | — |
| Previously reserved | [G](new/G/README.md) | 10¹⁵ | 6 × 8 | 54.175 | — | 50.997 | — |
| Previously reserved | [R](new/R/README.md) | 10¹⁵ | 6 × 4 | 42.409 | — | 40.504 | — |
| Previously reserved | [V](new/V/README.md) | 10¹⁵ | 5 × 9 | 45.406 | — | 47.966 | — |
| Previously reserved | [AA](new/AA/README.md) | 10¹⁵ | 5 × 10 | 40.494 | — | 45.283 | — |
| Previously reserved | [AE](new/AE/README.md) | 10¹⁵ | 7 × 10 | 51.242 | — | 49.406 | — |
| Previously reserved | [AM](new/AM/README.md) | 10¹⁵ | 8 × 2 | 51.992 | — | 52.372 | — |
| Previously reserved | [AN](new/AN/README.md) | 10¹⁵ | 5 × 7 | 41.379 | — | 41.901 | — |
| Previously reserved | [AS](new/AS/README.md) | 10¹⁵ | 6 × 7 | 45.825 | — | 47.088 | — |
| Previously reserved | [AY](new/AY/README.md) | 10¹⁵ | 8 × 6 | 45.092 | — | 44.055 | — |
| Previously reserved | [BD](new/BD/README.md) | 10¹⁵ | 6 × 6 | 46.219 | — | 49.862 | — |
| Previously reserved | [BH](new/BH/README.md) | 10¹⁵ | 5 × 7 | 43.589 | — | 46.662 | — |
| Previously reserved | [BJ](new/BJ/README.md) | 10¹⁵ | 5 × 6 | 46.884 | — | 47.851 | — |
| Previously reserved | [BO](new/BO/README.md) | 10¹⁵ | 6 × 4 | 40.385 | — | 43.195 | — |
| Previously reserved | [BP](new/BP/README.md) | 10¹⁵ | 5 × 6 | 45.842 | — | 47.316 | — |
| Previously reserved | [BQ](new/BQ/README.md) | 10¹⁵ | 7 × 9 | 48.227 | — | 49.057 | — |
| Previously reserved | [BT](new/BT/README.md) | 10¹⁵ | 4 × 4 | 42.995 | — | 42.986 | — |
| Previously reserved | [BU](new/BU/README.md) | 10¹⁵ | 8 × 7 | 44.738 | — | 45.968 | — |
| Previously reserved | [BW](new/BW/README.md) | 10¹⁵ | 5 × 6 | 48.159 | — | 47.262 | — |
| Previously reserved | [BY](new/BY/README.md) | 10¹⁵ | 6 × 5 | 48.004 | — | 45.529 | — |
| Previously reserved | [CI](new/CI/README.md) | 10¹⁵ | 5 × 8 | 43.164 | — | 45.969 | — |
| Previously reserved | [CJ](new/CJ/README.md) | 10¹⁵ | 4 × 10 | 49.310 | — | 49.419 | — |
| Previously reserved | [CO](new/CO/README.md) | 10¹⁵ | 6 × 8 | 48.880 | — | 48.483 | — |
| Previously reserved | [CR](new/CR/README.md) | 10¹⁵ | 5 × 4 | 44.320 | — | 45.419 | — |

## Pass 2 per-job medians in milliseconds

| Set | Example | Ticks | Fields × period | A | D | M | X |
| --- | --- | ---: | --- | ---: | ---: | ---: | ---: |
| Familiar | [D](applications/D/README.md) | 12 | 6 × 5 | 45.605 | 46.409 | 44.200 | 45.771 |
| Familiar | [G](applications/G/README.md) | 12 | 4 × 4 | 47.981 | 48.549 | 49.321 | 41.444 |
| Familiar | [R](applications/R/README.md) | 12 | 6 × 8 | 35.980 | 35.508 | 40.068 | 38.409 |
| Familiar | [V](applications/V/README.md) | 12 | 7 × 5 | 43.720 | 40.845 | 41.944 | 42.854 |
| Familiar | [AA](applications/AA/README.md) | 12 | 7 × 7 | 40.692 | 44.379 | 42.890 | 40.710 |
| Familiar | [AE](applications/AE/README.md) | 12 | 8 × 8 | 44.990 | 41.596 | 43.857 | 46.209 |
| Familiar | [AM](applications/AM/README.md) | 12 | 6 × 3 | 44.882 | 43.037 | 48.853 | 50.770 |
| Familiar | [AN](applications/AN/README.md) | 12 | 5 × 8 | 39.875 | 41.484 | 41.123 | 40.437 |
| Familiar | [AS](applications/AS/README.md) | 12 | 7 × 5 | 45.149 | 46.085 | 46.707 | 44.169 |
| Familiar | [AY](applications/AY/README.md) | 12 | 6 × 8 | 44.676 | 41.860 | 48.896 | 46.941 |
| Familiar | [BD](applications/BD/README.md) | 12 | 8 × 9 | 43.243 | 41.574 | 41.383 | 44.071 |
| Familiar | [BH](applications/BH/README.md) | 12 | 8 × 4 | 43.460 | 41.406 | 44.524 | 42.839 |
| Familiar | [BJ](applications/BJ/README.md) | 12 | 6 × 7 | 47.174 | 41.249 | 42.648 | 46.267 |
| Familiar | [BO](applications/BO/README.md) | 12 | 6 × 4 | 42.771 | 46.381 | 43.600 | 42.362 |
| Familiar | [BP](applications/BP/README.md) | 12 | 7 × 3 | 45.599 | 47.169 | 42.317 | 44.062 |
| Familiar | [BQ](applications/BQ/README.md) | 12 | 5 × 6 | 47.113 | 48.755 | 48.637 | 44.555 |
| Familiar | [BT](applications/BT/README.md) | 12 | 5 × 10 | 44.059 | 42.763 | 42.757 | 40.738 |
| Familiar | [BU](applications/BU/README.md) | 12 | 8 × 5 | 45.104 | 43.686 | 45.047 | 43.008 |
| Familiar | [BW](applications/BW/README.md) | 12 | 7 × 6 | 45.869 | 42.371 | 45.606 | 47.732 |
| Familiar | [BY](applications/BY/README.md) | 12 | 6 × 3 | 42.569 | 42.206 | 40.726 | 42.490 |
| Familiar | [CI](applications/CI/README.md) | 12 | 6 × 5 | 49.602 | 40.445 | 47.877 | 44.436 |
| Familiar | [CJ](applications/CJ/README.md) | 12 | 3 × 8 | 51.997 | 48.736 | 44.669 | 48.123 |
| Familiar | [CO](applications/CO/README.md) | 12 | 4 × 2 | 43.004 | 45.545 | 49.315 | 42.902 |
| Familiar | [CR](applications/CR/README.md) | 12 | 7 × 4 | 47.354 | 44.545 | 45.455 | 42.906 |
| Familiar | [D](applications/D/README.md) | 200,000 | 6 × 5 | 46.015 | 56.314 | 45.519 | 46.947 |
| Familiar | [G](applications/G/README.md) | 200,000 | 4 × 4 | 49.560 | 62.467 | 45.478 | 45.926 |
| Familiar | [R](applications/R/README.md) | 200,000 | 6 × 8 | 45.736 | 49.531 | 45.816 | 42.625 |
| Familiar | [V](applications/V/README.md) | 200,000 | 7 × 5 | 46.018 | 82.007 | 54.808 | 45.994 |
| Familiar | [AA](applications/AA/README.md) | 200,000 | 7 × 7 | 46.859 | 67.808 | 46.009 | 48.224 |
| Familiar | [AE](applications/AE/README.md) | 200,000 | 8 × 8 | 45.470 | 50.783 | 49.569 | 44.124 |
| Familiar | [AM](applications/AM/README.md) | 200,000 | 6 × 3 | 44.707 | 56.950 | 47.735 | 41.707 |
| Familiar | [AN](applications/AN/README.md) | 200,000 | 5 × 8 | 45.728 | 52.491 | 45.358 | 42.512 |
| Familiar | [AS](applications/AS/README.md) | 200,000 | 7 × 5 | 49.072 | 60.715 | 44.529 | 47.000 |
| Familiar | [AY](applications/AY/README.md) | 200,000 | 6 × 8 | 42.931 | 57.535 | 46.054 | 45.106 |
| Familiar | [BD](applications/BD/README.md) | 200,000 | 8 × 9 | 46.927 | 91.671 | 47.436 | 48.922 |
| Familiar | [BH](applications/BH/README.md) | 200,000 | 8 × 4 | 44.824 | 58.551 | 45.604 | 43.327 |
| Familiar | [BJ](applications/BJ/README.md) | 200,000 | 6 × 7 | 45.431 | 56.872 | 53.581 | 43.291 |
| Familiar | [BO](applications/BO/README.md) | 200,000 | 6 × 4 | 41.853 | 52.778 | 45.358 | 43.888 |
| Familiar | [BP](applications/BP/README.md) | 200,000 | 7 × 3 | 49.309 | 61.223 | 44.993 | 43.913 |
| Familiar | [BQ](applications/BQ/README.md) | 200,000 | 5 × 6 | 52.759 | 64.491 | 50.392 | 47.934 |
| Familiar | [BT](applications/BT/README.md) | 200,000 | 5 × 10 | 41.572 | 52.220 | 44.341 | 44.660 |
| Familiar | [BU](applications/BU/README.md) | 200,000 | 8 × 5 | 53.577 | 58.912 | 50.764 | 41.981 |
| Familiar | [BW](applications/BW/README.md) | 200,000 | 7 × 6 | 51.723 | 69.023 | 48.258 | 46.987 |
| Familiar | [BY](applications/BY/README.md) | 200,000 | 6 × 3 | 44.758 | 55.378 | 42.824 | 41.608 |
| Familiar | [CI](applications/CI/README.md) | 200,000 | 6 × 5 | 45.190 | 56.518 | 46.614 | 42.476 |
| Familiar | [CJ](applications/CJ/README.md) | 200,000 | 3 × 8 | 47.153 | 54.588 | 50.757 | 47.946 |
| Familiar | [CO](applications/CO/README.md) | 200,000 | 4 × 2 | 41.330 | 62.219 | 45.677 | 44.657 |
| Familiar | [CR](applications/CR/README.md) | 200,000 | 7 × 4 | 47.292 | 50.342 | 43.156 | 42.578 |
| Familiar | [D](applications/D/README.md) | 2,000,000 | 6 × 5 | 49.857 | 158.539 | 54.057 | 46.533 |
| Familiar | [G](applications/G/README.md) | 2,000,000 | 4 × 4 | 49.199 | 223.856 | 43.828 | 56.275 |
| Familiar | [R](applications/R/README.md) | 2,000,000 | 6 × 8 | 54.398 | 96.760 | 47.839 | 43.910 |
| Familiar | [V](applications/V/README.md) | 2,000,000 | 7 × 5 | 46.833 | 433.453 | 49.293 | 50.445 |
| Familiar | [AA](applications/AA/README.md) | 2,000,000 | 7 × 7 | 45.487 | 266.671 | 48.900 | 45.801 |
| Familiar | [AE](applications/AE/README.md) | 2,000,000 | 8 × 8 | 45.089 | 111.563 | 49.332 | 42.754 |
| Familiar | [AM](applications/AM/README.md) | 2,000,000 | 6 × 3 | 51.580 | 157.576 | 58.655 | 48.935 |
| Familiar | [AN](applications/AN/README.md) | 2,000,000 | 5 × 8 | 44.678 | 208.279 | 47.820 | 45.701 |
| Familiar | [AS](applications/AS/README.md) | 2,000,000 | 7 × 5 | 52.189 | 203.983 | 51.984 | 51.917 |
| Familiar | [AY](applications/AY/README.md) | 2,000,000 | 6 × 8 | 50.742 | 193.953 | 49.746 | 56.076 |
| Familiar | [BD](applications/BD/README.md) | 2,000,000 | 8 × 9 | 49.475 | 626.058 | 46.833 | 49.675 |
| Familiar | [BH](applications/BH/README.md) | 2,000,000 | 8 × 4 | 58.473 | 283.097 | 48.004 | 44.404 |
| Familiar | [BJ](applications/BJ/README.md) | 2,000,000 | 6 × 7 | 52.553 | 169.921 | 48.593 | 47.574 |
| Familiar | [BO](applications/BO/README.md) | 2,000,000 | 6 × 4 | 42.710 | 157.674 | 48.792 | 39.317 |
| Familiar | [BP](applications/BP/README.md) | 2,000,000 | 7 × 3 | 54.040 | 211.905 | 63.825 | 53.412 |
| Familiar | [BQ](applications/BQ/README.md) | 2,000,000 | 5 × 6 | 63.208 | 287.256 | 50.864 | 45.469 |
| Familiar | [BT](applications/BT/README.md) | 2,000,000 | 5 × 10 | 48.145 | 168.867 | 43.577 | 47.393 |
| Familiar | [BU](applications/BU/README.md) | 2,000,000 | 8 × 5 | 50.144 | 237.798 | 48.588 | 44.318 |
| Familiar | [BW](applications/BW/README.md) | 2,000,000 | 7 × 6 | 49.273 | 291.817 | 51.345 | 60.275 |
| Familiar | [BY](applications/BY/README.md) | 2,000,000 | 6 × 3 | 46.202 | 167.249 | 48.319 | 45.826 |
| Familiar | [CI](applications/CI/README.md) | 2,000,000 | 6 × 5 | 47.803 | 203.093 | 54.630 | 55.741 |
| Familiar | [CJ](applications/CJ/README.md) | 2,000,000 | 3 × 8 | 49.136 | 156.887 | 49.078 | 55.306 |
| Familiar | [CO](applications/CO/README.md) | 2,000,000 | 4 × 2 | 49.210 | 262.443 | 52.088 | 49.355 |
| Familiar | [CR](applications/CR/README.md) | 2,000,000 | 7 × 4 | 46.895 | 142.313 | 50.698 | 44.815 |
| Familiar | [D](applications/D/README.md) | 10¹⁵ | 6 × 5 | 45.112 | — | 48.596 | 44.954 |
| Familiar | [G](applications/G/README.md) | 10¹⁵ | 4 × 4 | 44.377 | — | 42.362 | 40.858 |
| Familiar | [R](applications/R/README.md) | 10¹⁵ | 6 × 8 | 46.412 | — | 43.824 | 41.361 |
| Familiar | [V](applications/V/README.md) | 10¹⁵ | 7 × 5 | 43.973 | — | 44.353 | 42.727 |
| Familiar | [AA](applications/AA/README.md) | 10¹⁵ | 7 × 7 | 41.608 | — | 52.822 | 41.496 |
| Familiar | [AE](applications/AE/README.md) | 10¹⁵ | 8 × 8 | 47.077 | — | 47.050 | 43.222 |
| Familiar | [AM](applications/AM/README.md) | 10¹⁵ | 6 × 3 | 43.912 | — | 47.716 | 44.245 |
| Familiar | [AN](applications/AN/README.md) | 10¹⁵ | 5 × 8 | 43.091 | — | 42.156 | 40.099 |
| Familiar | [AS](applications/AS/README.md) | 10¹⁵ | 7 × 5 | 49.420 | — | 48.430 | 44.426 |
| Familiar | [AY](applications/AY/README.md) | 10¹⁵ | 6 × 8 | 48.905 | — | 49.647 | 42.882 |
| Familiar | [BD](applications/BD/README.md) | 10¹⁵ | 8 × 9 | 43.959 | — | 46.386 | 41.599 |
| Familiar | [BH](applications/BH/README.md) | 10¹⁵ | 8 × 4 | 45.092 | — | 47.074 | 41.268 |
| Familiar | [BJ](applications/BJ/README.md) | 10¹⁵ | 6 × 7 | 51.758 | — | 49.047 | 45.633 |
| Familiar | [BO](applications/BO/README.md) | 10¹⁵ | 6 × 4 | 44.564 | — | 45.160 | 45.559 |
| Familiar | [BP](applications/BP/README.md) | 10¹⁵ | 7 × 3 | 43.801 | — | 45.843 | 44.127 |
| Familiar | [BQ](applications/BQ/README.md) | 10¹⁵ | 5 × 6 | 48.176 | — | 54.455 | 47.377 |
| Familiar | [BT](applications/BT/README.md) | 10¹⁵ | 5 × 10 | 44.880 | — | 43.061 | 41.570 |
| Familiar | [BU](applications/BU/README.md) | 10¹⁵ | 8 × 5 | 42.240 | — | 47.938 | 43.208 |
| Familiar | [BW](applications/BW/README.md) | 10¹⁵ | 7 × 6 | 42.753 | — | 44.745 | 42.745 |
| Familiar | [BY](applications/BY/README.md) | 10¹⁵ | 6 × 3 | 41.156 | — | 42.932 | 42.247 |
| Familiar | [CI](applications/CI/README.md) | 10¹⁵ | 6 × 5 | 44.491 | — | 45.736 | 43.428 |
| Familiar | [CJ](applications/CJ/README.md) | 10¹⁵ | 3 × 8 | 44.350 | — | 42.382 | 40.267 |
| Familiar | [CO](applications/CO/README.md) | 10¹⁵ | 4 × 2 | 46.143 | — | 46.814 | 47.252 |
| Familiar | [CR](applications/CR/README.md) | 10¹⁵ | 7 × 4 | 44.112 | — | 43.001 | 43.461 |
| Previously reserved | [D](new/D/README.md) | 12 | 8 × 7 | 46.228 | 41.800 | 45.036 | — |
| Previously reserved | [G](new/G/README.md) | 12 | 6 × 8 | 49.454 | 44.954 | 47.774 | — |
| Previously reserved | [R](new/R/README.md) | 12 | 6 × 4 | 46.176 | 39.604 | 44.384 | — |
| Previously reserved | [V](new/V/README.md) | 12 | 5 × 9 | 42.448 | 43.422 | 45.825 | — |
| Previously reserved | [AA](new/AA/README.md) | 12 | 5 × 10 | 44.143 | 39.624 | 44.981 | — |
| Previously reserved | [AE](new/AE/README.md) | 12 | 7 × 10 | 44.600 | 40.289 | 52.523 | — |
| Previously reserved | [AM](new/AM/README.md) | 12 | 8 × 2 | 45.517 | 45.247 | 46.555 | — |
| Previously reserved | [AN](new/AN/README.md) | 12 | 5 × 7 | 38.866 | 40.347 | 43.552 | — |
| Previously reserved | [AS](new/AS/README.md) | 12 | 6 × 7 | 48.573 | 46.220 | 43.268 | — |
| Previously reserved | [AY](new/AY/README.md) | 12 | 8 × 6 | 54.149 | 45.842 | 45.733 | — |
| Previously reserved | [BD](new/BD/README.md) | 12 | 6 × 6 | 46.143 | 43.382 | 46.603 | — |
| Previously reserved | [BH](new/BH/README.md) | 12 | 5 × 7 | 45.083 | 44.327 | 44.425 | — |
| Previously reserved | [BJ](new/BJ/README.md) | 12 | 5 × 6 | 43.635 | 40.660 | 42.433 | — |
| Previously reserved | [BO](new/BO/README.md) | 12 | 6 × 4 | 38.067 | 38.531 | 39.800 | — |
| Previously reserved | [BP](new/BP/README.md) | 12 | 5 × 6 | 45.297 | 43.693 | 46.741 | — |
| Previously reserved | [BQ](new/BQ/README.md) | 12 | 7 × 9 | 48.622 | 48.070 | 42.772 | — |
| Previously reserved | [BT](new/BT/README.md) | 12 | 4 × 4 | 38.787 | 35.570 | 36.349 | — |
| Previously reserved | [BU](new/BU/README.md) | 12 | 8 × 7 | 45.272 | 40.850 | 44.355 | — |
| Previously reserved | [BW](new/BW/README.md) | 12 | 5 × 6 | 46.012 | 45.415 | 45.503 | — |
| Previously reserved | [BY](new/BY/README.md) | 12 | 6 × 5 | 47.132 | 46.290 | 47.586 | — |
| Previously reserved | [CI](new/CI/README.md) | 12 | 5 × 8 | 52.334 | 42.767 | 40.500 | — |
| Previously reserved | [CJ](new/CJ/README.md) | 12 | 4 × 10 | 43.964 | 44.830 | 47.568 | — |
| Previously reserved | [CO](new/CO/README.md) | 12 | 6 × 8 | 41.481 | 40.915 | 45.189 | — |
| Previously reserved | [CR](new/CR/README.md) | 12 | 5 × 4 | 47.411 | 41.646 | 44.524 | — |
| Previously reserved | [D](new/D/README.md) | 200,000 | 8 × 7 | 48.221 | 73.659 | 49.819 | — |
| Previously reserved | [G](new/G/README.md) | 200,000 | 6 × 8 | 60.335 | 69.800 | 46.683 | — |
| Previously reserved | [R](new/R/README.md) | 200,000 | 6 × 4 | 47.282 | 70.032 | 45.529 | — |
| Previously reserved | [V](new/V/README.md) | 200,000 | 5 × 9 | 44.096 | 60.302 | 47.004 | — |
| Previously reserved | [AA](new/AA/README.md) | 200,000 | 5 × 10 | 40.551 | 57.775 | 39.985 | — |
| Previously reserved | [AE](new/AE/README.md) | 200,000 | 7 × 10 | 58.782 | 66.410 | 50.185 | — |
| Previously reserved | [AM](new/AM/README.md) | 200,000 | 8 × 2 | 45.256 | 56.133 | 46.924 | — |
| Previously reserved | [AN](new/AN/README.md) | 200,000 | 5 × 7 | 46.517 | 64.114 | 43.989 | — |
| Previously reserved | [AS](new/AS/README.md) | 200,000 | 6 × 7 | 50.195 | 53.562 | 46.103 | — |
| Previously reserved | [AY](new/AY/README.md) | 200,000 | 8 × 6 | 44.345 | 60.192 | 52.895 | — |
| Previously reserved | [BD](new/BD/README.md) | 200,000 | 6 × 6 | 47.438 | 63.776 | 44.013 | — |
| Previously reserved | [BH](new/BH/README.md) | 200,000 | 5 × 7 | 43.412 | 53.672 | 43.889 | — |
| Previously reserved | [BJ](new/BJ/README.md) | 200,000 | 5 × 6 | 47.429 | 59.823 | 43.611 | — |
| Previously reserved | [BO](new/BO/README.md) | 200,000 | 6 × 4 | 47.963 | 57.171 | 42.860 | — |
| Previously reserved | [BP](new/BP/README.md) | 200,000 | 5 × 6 | 53.399 | 63.442 | 50.332 | — |
| Previously reserved | [BQ](new/BQ/README.md) | 200,000 | 7 × 9 | 49.399 | 69.960 | 50.229 | — |
| Previously reserved | [BT](new/BT/README.md) | 200,000 | 4 × 4 | 44.945 | 61.532 | 51.994 | — |
| Previously reserved | [BU](new/BU/README.md) | 200,000 | 8 × 7 | 45.378 | 57.807 | 46.033 | — |
| Previously reserved | [BW](new/BW/README.md) | 200,000 | 5 × 6 | 43.243 | 50.107 | 48.275 | — |
| Previously reserved | [BY](new/BY/README.md) | 200,000 | 6 × 5 | 49.018 | 60.968 | 43.659 | — |
| Previously reserved | [CI](new/CI/README.md) | 200,000 | 5 × 8 | 44.021 | 52.798 | 40.823 | — |
| Previously reserved | [CJ](new/CJ/README.md) | 200,000 | 4 × 10 | 53.035 | 56.931 | 47.638 | — |
| Previously reserved | [CO](new/CO/README.md) | 200,000 | 6 × 8 | 54.106 | 61.510 | 48.361 | — |
| Previously reserved | [CR](new/CR/README.md) | 200,000 | 5 × 4 | 45.753 | 48.296 | 44.346 | — |
| Previously reserved | [D](new/D/README.md) | 2,000,000 | 8 × 7 | 51.571 | 315.577 | 52.736 | — |
| Previously reserved | [G](new/G/README.md) | 2,000,000 | 6 × 8 | 51.214 | 205.608 | 60.358 | — |
| Previously reserved | [R](new/R/README.md) | 2,000,000 | 6 × 4 | 45.680 | 318.776 | 49.520 | — |
| Previously reserved | [V](new/V/README.md) | 2,000,000 | 5 × 9 | 46.544 | 239.096 | 48.838 | — |
| Previously reserved | [AA](new/AA/README.md) | 2,000,000 | 5 × 10 | 47.839 | 245.946 | 55.840 | — |
| Previously reserved | [AE](new/AE/README.md) | 2,000,000 | 7 × 10 | 54.661 | 239.830 | 53.909 | — |
| Previously reserved | [AM](new/AM/README.md) | 2,000,000 | 8 × 2 | 57.597 | 162.537 | 52.325 | — |
| Previously reserved | [AN](new/AN/README.md) | 2,000,000 | 5 × 7 | 49.803 | 314.820 | 48.901 | — |
| Previously reserved | [AS](new/AS/README.md) | 2,000,000 | 6 × 7 | 57.464 | 148.156 | 46.414 | — |
| Previously reserved | [AY](new/AY/README.md) | 2,000,000 | 8 × 6 | 55.483 | 166.327 | 51.860 | — |
| Previously reserved | [BD](new/BD/README.md) | 2,000,000 | 6 × 6 | 48.185 | 287.605 | 57.768 | — |
| Previously reserved | [BH](new/BH/README.md) | 2,000,000 | 5 × 7 | 47.209 | 166.655 | 49.458 | — |
| Previously reserved | [BJ](new/BJ/README.md) | 2,000,000 | 5 × 6 | 47.733 | 191.682 | 56.595 | — |
| Previously reserved | [BO](new/BO/README.md) | 2,000,000 | 6 × 4 | 55.084 | 189.360 | 49.177 | — |
| Previously reserved | [BP](new/BP/README.md) | 2,000,000 | 5 × 6 | 56.997 | 262.256 | 49.180 | — |
| Previously reserved | [BQ](new/BQ/README.md) | 2,000,000 | 7 × 9 | 57.885 | 275.807 | 55.542 | — |
| Previously reserved | [BT](new/BT/README.md) | 2,000,000 | 4 × 4 | 57.654 | 226.199 | 43.814 | — |
| Previously reserved | [BU](new/BU/README.md) | 2,000,000 | 8 × 7 | 47.631 | 224.919 | 53.076 | — |
| Previously reserved | [BW](new/BW/README.md) | 2,000,000 | 5 × 6 | 46.264 | 127.629 | 59.273 | — |
| Previously reserved | [BY](new/BY/README.md) | 2,000,000 | 6 × 5 | 57.756 | 258.558 | 50.185 | — |
| Previously reserved | [CI](new/CI/README.md) | 2,000,000 | 5 × 8 | 52.448 | 197.980 | 46.539 | — |
| Previously reserved | [CJ](new/CJ/README.md) | 2,000,000 | 4 × 10 | 60.872 | 181.656 | 52.059 | — |
| Previously reserved | [CO](new/CO/README.md) | 2,000,000 | 6 × 8 | 51.594 | 186.165 | 51.039 | — |
| Previously reserved | [CR](new/CR/README.md) | 2,000,000 | 5 × 4 | 53.530 | 134.043 | 50.403 | — |
| Previously reserved | [D](new/D/README.md) | 10¹⁵ | 8 × 7 | 46.580 | — | 49.671 | — |
| Previously reserved | [G](new/G/README.md) | 10¹⁵ | 6 × 8 | 41.792 | — | 46.327 | — |
| Previously reserved | [R](new/R/README.md) | 10¹⁵ | 6 × 4 | 39.474 | — | 39.951 | — |
| Previously reserved | [V](new/V/README.md) | 10¹⁵ | 5 × 9 | 41.899 | — | 46.872 | — |
| Previously reserved | [AA](new/AA/README.md) | 10¹⁵ | 5 × 10 | 46.909 | — | 44.613 | — |
| Previously reserved | [AE](new/AE/README.md) | 10¹⁵ | 7 × 10 | 48.198 | — | 55.386 | — |
| Previously reserved | [AM](new/AM/README.md) | 10¹⁵ | 8 × 2 | 45.623 | — | 47.213 | — |
| Previously reserved | [AN](new/AN/README.md) | 10¹⁵ | 5 × 7 | 46.806 | — | 46.714 | — |
| Previously reserved | [AS](new/AS/README.md) | 10¹⁵ | 6 × 7 | 48.119 | — | 46.372 | — |
| Previously reserved | [AY](new/AY/README.md) | 10¹⁵ | 8 × 6 | 43.795 | — | 44.935 | — |
| Previously reserved | [BD](new/BD/README.md) | 10¹⁵ | 6 × 6 | 41.201 | — | 42.723 | — |
| Previously reserved | [BH](new/BH/README.md) | 10¹⁵ | 5 × 7 | 41.043 | — | 42.082 | — |
| Previously reserved | [BJ](new/BJ/README.md) | 10¹⁵ | 5 × 6 | 49.835 | — | 46.715 | — |
| Previously reserved | [BO](new/BO/README.md) | 10¹⁵ | 6 × 4 | 46.577 | — | 55.218 | — |
| Previously reserved | [BP](new/BP/README.md) | 10¹⁵ | 5 × 6 | 41.472 | — | 47.718 | — |
| Previously reserved | [BQ](new/BQ/README.md) | 10¹⁵ | 7 × 9 | 46.734 | — | 47.267 | — |
| Previously reserved | [BT](new/BT/README.md) | 10¹⁵ | 4 × 4 | 43.964 | — | 45.074 | — |
| Previously reserved | [BU](new/BU/README.md) | 10¹⁵ | 8 × 7 | 42.117 | — | 48.394 | — |
| Previously reserved | [BW](new/BW/README.md) | 10¹⁵ | 5 × 6 | 50.042 | — | 47.782 | — |
| Previously reserved | [BY](new/BY/README.md) | 10¹⁵ | 6 × 5 | 44.259 | — | 45.282 | — |
| Previously reserved | [CI](new/CI/README.md) | 10¹⁵ | 5 × 8 | 45.862 | — | 46.973 | — |
| Previously reserved | [CJ](new/CJ/README.md) | 10¹⁵ | 4 × 10 | 43.829 | — | 47.197 | — |
| Previously reserved | [CO](new/CO/README.md) | 10¹⁵ | 6 × 8 | 41.892 | — | 41.623 | — |
| Previously reserved | [CR](new/CR/README.md) | 10¹⁵ | 5 × 4 | 39.708 | — | 44.926 | — |
