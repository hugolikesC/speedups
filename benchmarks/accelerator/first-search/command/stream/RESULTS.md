# Speedfind 1.1 from launch through output

[Plan](PLAN.md) · [How the method was chosen](../../choice/RESULTS.md) · [Output study](../../output/RESULTS.md) · [Measurements](measurements) · [Audit](audit.py)

The main gain was lower memory consumption on dense output. On 2,048 copies of one tiny file with all 4,096 terms present, peak resident memory fell from about 269 MiB to 6.4 MiB. The original command took 1.88× to 2.09× as long. On the same input with no matches, the time advantage disappeared. The build that changed just the writer recovered most of the memory saving.

On 96 synthetic folder searches, only the 1,024-term group cleared our two-pass 1.10× time rule against the original. The original took 1.20× and 1.25× as long as the new command. Across the 100 project-file requests, total time changed by less than 2% per pass. Neither collection cleared the rule against the fastest alternative per job.

## Launch to exit

We timed 11,760 launches. Each included opening the list of terms and all documents, preparing one search, collecting JSON and waiting for exit. Python byte membership gave the expected listing. Each output was compared byte for byte after timing. No search index was reused. The system could keep file pages in memory. Installation, test generation and reference calculations were outside the clock.

Each pass had five shuffled blocks per job. The second reversed job and program order. The ratio is the sum of the original per-job medians divided by the corresponding new sum. Above one favors 1.1. Project jobs are previous queries on the published source tree. Folder jobs are 24 synthetic designs at four sizes. They use the same file contents as the in-memory study. The comparisons are follow-ups, with no distributional claim.

| Collection | Terms | Jobs | Pass 1 | Pass 2 | At least 1.10× twice |
| --- | ---: | ---: | ---: | ---: | --- |
| project | 1 | 24 | 1.001× | 1.008× | No |
| project | 8 | 24 | 1.002× | 1.014× | No |
| project | 64 | 24 | 0.999× | 1.017× | No |
| project | 192 | 24 | 1.017× | 1.033× | No |
| project | 1,024 | 4 | 0.974× | 0.977× | No |
| project | All | 100 | 1.003× | 1.017× | No |
| folders | 8 | 24 | 1.013× | 0.985× | No |
| folders | 64 | 24 | 1.101× | 1.014× | No |
| folders | 256 | 24 | 1.037× | 1.045× | No |
| folders | 1,024 | 24 | 1.196× | 1.250× | Yes |
| folders | All | 96 | 1.108× | 1.092× | No |

## Peak memory and output time

We measured 180 more launches with 4,096 identical queries. At 2,048 file arguments the dense response contains 8,388,608 matches and 39,680,002 bytes of JSON. Each file argument names the same one-byte file. The sparse response has no matches. The benchmark includes writing stdout to a temporary file. Every byte was checked afterwards. Memory is the median child high-water mark from wait4 on macOS. A positive reduction favors the new command. Only a reduction of at least 10% in both passes counts as a memory gain.

| Case | Files | Pass | Original MiB | Writer MiB | 1.1 MiB | Original ms | Writer ms | 1.1 ms | Time ratio | RSS reduction |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| dense | 128 | 1 | 22.27 | 4.44 | 4.14 | 26.00 | 17.58 | 17.55 | 1.482× | 81.4% |
| dense | 128 | 2 | 22.27 | 4.44 | 4.16 | 25.96 | 17.08 | 17.00 | 1.527× | 81.3% |
| dense | 512 | 1 | 72.97 | 4.89 | 4.67 | 81.79 | 42.26 | 40.32 | 2.029× | 93.6% |
| dense | 512 | 2 | 71.84 | 4.89 | 4.58 | 74.62 | 38.65 | 39.28 | 1.900× | 93.6% |
| dense | 2,048 | 1 | 269.39 | 6.64 | 6.33 | 275.75 | 134.92 | 131.79 | 2.092× | 97.7% |
| dense | 2,048 | 2 | 269.34 | 6.64 | 6.36 | 272.83 | 121.45 | 145.50 | 1.875× | 97.6% |
| sparse | 128 | 1 | 4.78 | 4.20 | 3.92 | 11.03 | 10.90 | 10.66 | 1.034× | 18.0% |
| sparse | 128 | 2 | 4.70 | 4.23 | 3.95 | 12.93 | 13.34 | 12.89 | 1.003× | 15.9% |
| sparse | 512 | 1 | 5.25 | 4.70 | 4.39 | 21.13 | 21.78 | 22.13 | 0.955× | 16.4% |
| sparse | 512 | 2 | 5.27 | 4.62 | 4.45 | 20.19 | 19.75 | 20.35 | 0.992× | 15.4% |
| sparse | 2,048 | 1 | 7.05 | 6.48 | 6.09 | 58.40 | 58.00 | 58.64 | 0.996× | 13.5% |
| sparse | 2,048 | 2 | 6.98 | 6.45 | 6.22 | 57.13 | 57.50 | 57.59 | 0.992× | 11.0% |

## Individual reversals

Writer only retains the original matcher and changes the output code. Best other uses the lowest median from the earlier trie, pair filter and Rust Aho–Corasick programs separately for each job. This uses hindsight. Median and minimum refer to individual ratios. The last column counts jobs for the new command.

| Collection | Terms | Pass | Control | Ratio | Median | Minimum | Wins / ties / losses |
| --- | ---: | ---: | --- | ---: | ---: | ---: | --- |
| project | 1 | 1 | Original | 1.001× | 1.001× | 0.904× | 13 / 0 / 11 |
| project | 1 | 2 | Original | 1.008× | 1.001× | 0.909× | 13 / 0 / 11 |
| project | 1 | 1 | Writer only | 1.004× | 1.000× | 0.914× | 12 / 0 / 12 |
| project | 1 | 2 | Writer only | 0.989× | 0.989× | 0.852× | 7 / 0 / 17 |
| project | 1 | 1 | Best other | 0.946× | 0.959× | 0.854× | 3 / 0 / 21 |
| project | 1 | 2 | Best other | 0.947× | 0.959× | 0.838× | 3 / 0 / 21 |
| project | 8 | 1 | Original | 1.002× | 1.006× | 0.910× | 13 / 0 / 11 |
| project | 8 | 2 | Original | 1.014× | 0.999× | 0.856× | 12 / 0 / 12 |
| project | 8 | 1 | Writer only | 0.991× | 0.998× | 0.764× | 11 / 0 / 13 |
| project | 8 | 2 | Writer only | 0.984× | 0.983× | 0.896× | 8 / 0 / 16 |
| project | 8 | 1 | Best other | 0.939× | 0.948× | 0.759× | 1 / 0 / 23 |
| project | 8 | 2 | Best other | 0.939× | 0.946× | 0.777× | 3 / 0 / 21 |
| project | 64 | 1 | Original | 0.999× | 1.025× | 0.744× | 17 / 0 / 7 |
| project | 64 | 2 | Original | 1.017× | 1.029× | 0.772× | 20 / 0 / 4 |
| project | 64 | 1 | Writer only | 1.000× | 1.024× | 0.822× | 15 / 0 / 9 |
| project | 64 | 2 | Writer only | 1.007× | 1.012× | 0.770× | 15 / 0 / 9 |
| project | 64 | 1 | Best other | 0.968× | 0.999× | 0.797× | 11 / 0 / 13 |
| project | 64 | 2 | Best other | 1.010× | 1.027× | 0.823× | 16 / 0 / 8 |
| project | 192 | 1 | Original | 1.017× | 1.022× | 0.868× | 17 / 0 / 7 |
| project | 192 | 2 | Original | 1.033× | 1.019× | 0.852× | 16 / 0 / 8 |
| project | 192 | 1 | Writer only | 1.082× | 1.017× | 0.840× | 15 / 0 / 9 |
| project | 192 | 2 | Writer only | 1.040× | 1.037× | 0.805× | 17 / 0 / 7 |
| project | 192 | 1 | Best other | 1.018× | 1.008× | 0.857× | 13 / 0 / 11 |
| project | 192 | 2 | Best other | 1.002× | 1.006× | 0.844× | 15 / 0 / 9 |
| project | 1,024 | 1 | Original | 0.974× | 0.985× | 0.876× | 2 / 0 / 2 |
| project | 1,024 | 2 | Original | 0.977× | 0.979× | 0.929× | 2 / 0 / 2 |
| project | 1,024 | 1 | Writer only | 0.955× | 0.956× | 0.907× | 1 / 0 / 3 |
| project | 1,024 | 2 | Writer only | 0.937× | 0.927× | 0.895× | 0 / 0 / 4 |
| project | 1,024 | 1 | Best other | 0.979× | 0.994× | 0.917× | 1 / 0 / 3 |
| project | 1,024 | 2 | Best other | 1.001× | 1.013× | 0.908× | 2 / 0 / 2 |
| project | All | 1 | Original | 1.003× | 1.013× | 0.744× | 62 / 0 / 38 |
| project | All | 2 | Original | 1.017× | 1.015× | 0.772× | 63 / 0 / 37 |
| project | All | 1 | Writer only | 1.017× | 1.006× | 0.764× | 54 / 0 / 46 |
| project | All | 2 | Writer only | 1.002× | 0.996× | 0.770× | 47 / 0 / 53 |
| project | All | 1 | Best other | 0.969× | 0.980× | 0.759× | 29 / 0 / 71 |
| project | All | 2 | Best other | 0.975× | 0.981× | 0.777× | 39 / 0 / 61 |
| folders | 8 | 1 | Original | 1.013× | 1.023× | 0.764× | 17 / 0 / 7 |
| folders | 8 | 2 | Original | 0.985× | 0.993× | 0.782× | 11 / 0 / 13 |
| folders | 8 | 1 | Writer only | 0.980× | 0.984× | 0.865× | 11 / 0 / 13 |
| folders | 8 | 2 | Writer only | 0.980× | 0.990× | 0.801× | 9 / 0 / 15 |
| folders | 8 | 1 | Best other | 0.968× | 0.977× | 0.780× | 9 / 0 / 15 |
| folders | 8 | 2 | Best other | 0.947× | 0.973× | 0.764× | 6 / 0 / 18 |
| folders | 64 | 1 | Original | 1.101× | 1.028× | 0.808× | 17 / 0 / 7 |
| folders | 64 | 2 | Original | 1.014× | 0.996× | 0.902× | 11 / 0 / 13 |
| folders | 64 | 1 | Writer only | 1.051× | 1.019× | 0.872× | 15 / 0 / 9 |
| folders | 64 | 2 | Writer only | 0.985× | 0.984× | 0.811× | 9 / 0 / 15 |
| folders | 64 | 1 | Best other | 0.987× | 0.983× | 0.827× | 6 / 0 / 18 |
| folders | 64 | 2 | Best other | 0.938× | 0.964× | 0.638× | 7 / 0 / 17 |
| folders | 256 | 1 | Original | 1.037× | 1.049× | 0.807× | 18 / 0 / 6 |
| folders | 256 | 2 | Original | 1.045× | 1.026× | 0.805× | 19 / 0 / 5 |
| folders | 256 | 1 | Writer only | 1.024× | 1.020× | 0.873× | 16 / 0 / 8 |
| folders | 256 | 2 | Writer only | 1.017× | 1.021× | 0.783× | 13 / 0 / 11 |
| folders | 256 | 1 | Best other | 0.990× | 1.006× | 0.759× | 13 / 0 / 11 |
| folders | 256 | 2 | Best other | 1.024× | 1.050× | 0.827× | 17 / 0 / 7 |
| folders | 1,024 | 1 | Original | 1.196× | 1.246× | 0.703× | 21 / 0 / 3 |
| folders | 1,024 | 2 | Original | 1.250× | 1.228× | 0.937× | 21 / 0 / 3 |
| folders | 1,024 | 1 | Writer only | 1.191× | 1.239× | 0.764× | 22 / 0 / 2 |
| folders | 1,024 | 2 | Writer only | 1.232× | 1.233× | 0.952× | 21 / 0 / 3 |
| folders | 1,024 | 1 | Best other | 0.971× | 1.002× | 0.776× | 12 / 0 / 12 |
| folders | 1,024 | 2 | Best other | 1.001× | 1.000× | 0.844× | 12 / 0 / 12 |
| folders | All | 1 | Original | 1.108× | 1.044× | 0.703× | 73 / 0 / 23 |
| folders | All | 2 | Original | 1.092× | 1.032× | 0.782× | 62 / 0 / 34 |
| folders | All | 1 | Writer only | 1.082× | 1.023× | 0.764× | 64 / 0 / 32 |
| folders | All | 2 | Writer only | 1.070× | 1.018× | 0.783× | 52 / 0 / 44 |
| folders | All | 1 | Best other | 0.980× | 0.990× | 0.759× | 40 / 0 / 56 |
| folders | All | 2 | Best other | 0.974× | 0.993× | 0.638× | 42 / 0 / 54 |

## Summed medians in milliseconds

| Collection | Terms | Pass | 1.1 | Original | Writer | Trie | Pairs | Rust |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| project | 1 | 1 | 271.503 | 271.700 | 272.630 | 270.237 | 272.872 | 260.237 |
| project | 1 | 2 | 262.346 | 264.548 | 259.578 | 262.174 | 262.438 | 252.775 |
| project | 8 | 1 | 279.447 | 279.883 | 277.015 | 285.740 | 275.393 | 265.024 |
| project | 8 | 2 | 290.623 | 294.821 | 286.083 | 292.503 | 290.196 | 276.846 |
| project | 64 | 1 | 283.662 | 283.488 | 283.528 | 293.403 | 290.155 | 283.398 |
| project | 64 | 2 | 261.355 | 265.831 | 263.197 | 273.247 | 274.430 | 270.869 |
| project | 192 | 1 | 291.651 | 296.536 | 315.666 | 324.161 | 303.629 | 323.618 |
| project | 192 | 2 | 272.375 | 281.382 | 283.213 | 294.063 | 278.438 | 304.359 |
| project | 1,024 | 1 | 51.115 | 49.774 | 48.836 | 50.041 | 52.748 | 53.795 |
| project | 1,024 | 2 | 48.997 | 47.864 | 45.924 | 49.374 | 49.311 | 51.440 |
| project | All | 1 | 1177.378 | 1181.381 | 1197.675 | 1223.581 | 1194.796 | 1186.071 |
| project | All | 2 | 1135.696 | 1154.446 | 1137.996 | 1171.360 | 1154.814 | 1156.290 |
| folders | 8 | 1 | 225.131 | 228.121 | 220.562 | 222.244 | 233.521 | 223.784 |
| folders | 8 | 2 | 219.953 | 216.742 | 215.453 | 217.417 | 223.237 | 212.551 |
| folders | 64 | 1 | 544.733 | 599.488 | 572.682 | 586.683 | 572.846 | 545.514 |
| folders | 64 | 2 | 579.641 | 587.865 | 570.915 | 584.215 | 588.133 | 565.950 |
| folders | 256 | 1 | 286.602 | 297.251 | 293.514 | 296.662 | 307.026 | 296.057 |
| folders | 256 | 2 | 260.988 | 272.781 | 265.518 | 274.196 | 283.978 | 283.256 |
| folders | 1,024 | 1 | 519.310 | 621.020 | 618.741 | 515.110 | 583.576 | 551.071 |
| folders | 1,024 | 2 | 515.206 | 644.073 | 634.895 | 531.055 | 589.770 | 567.764 |
| folders | All | 1 | 1575.776 | 1745.880 | 1705.499 | 1620.698 | 1696.969 | 1616.426 |
| folders | All | 2 | 1575.787 | 1721.462 | 1686.781 | 1606.884 | 1685.118 | 1629.521 |

## Reproduction

The runs used Go 1.27.5 with one logical processor and the same Rust control as the [first launch study](../RESULTS.md) on one Apple Silicon Mac. The first command below rebuilds the input identities, checks the recorded control binaries against that study, cross-checks response digests across passes, and regenerates all tables. It does not repeat the searches. The remaining commands use Go, Rust and Python 3.10 or later in a trusted complete checkout to rebuild, check and measure the programs. The historical comparison requires identical control binaries. Use the original toolchains and settings.

~~~sh
python3 -IBS -bb audit.py verify
work=$(mktemp -d)
python3 -IBS -bb compile.py "$work/bin"
go test .
python3 -IBS -bb check.py "$work/bin/speedfind"
python3 -IBS -bb launch.py "$work/bin" "$work/times"
python3 -IBS -bb memory.py "$work/bin" "$work/times"
~~~
