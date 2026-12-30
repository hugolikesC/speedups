# How many jobs finished per minute?

[Question and protocol](PLAN.md) · [How to read the data](README.md) · [Observations](observations.json)

Rates count responses passing the stated mechanical checks. Every run includes preparation and the slowest response. Combined rates divide the total passing count by the total elapsed time. Setup is mean preparation per run. Swap is the largest observed system-wide increase in swap-out during any run in that row.

## Index

| Active | Pass 1 | Pass 2 | Combined | Valid | Setup s | Peak | Swap MiB |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | 10.37 | 9.09 | 9.69 | 2/2 | 0.58 | 1 | 0.0 |
| 2 | 17.62 | 20.09 | 18.77 | 4/4 | 0.49 | 2 | 0.0 |
| 4 | 30.83 | 32.70 | 31.74 | 8/8 | 0.64 | 4 | 0.0 |
| 8 | 18.43 | 29.28 | 22.62 | 16/16 | 0.90 | 8 | 44.4 |
| 12 | 64.79 | 45.19 | 53.25 | 24/24 | 3.67 | 12 | 0.0 |
| 16 | 63.08 | 60.76 | 61.90 | 32/32 | 3.27 | 16 | 86.9 |
| 24 | 72.97 | 71.26 | 72.12 | 47/48 | 6.59 | 24 | 310.1 |
| 32 | 36.56 | 46.24 | 40.83 | 64/64 | 11.85 | 32 | 693.4 |
| 48 | 30.26 | — | 30.26 | 48/48 | 18.45 | 48 | 510.1 |

Fastest combined count **24**. Smallest within 10% **24**. Pass winners 24 and 24.

## Test

| Active | Pass 1 | Pass 2 | Combined | Valid | Setup s | Peak | Swap MiB |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 12 | 37.25 | 38.69 | 37.95 | 60/60 | 2.07 | 12 | 0.0 |
| 16 | 39.95 | 15.12 | 21.93 | 60/60 | 6.26 | 16 | 32.1 |
| 20 | 113.36 | 109.77 | 111.54 | 60/60 | 5.32 | 20 | 0.0 |
| 24 | 110.19 | 41.52 | 60.32 | 60/60 | 7.08 | 24 | 0.0 |

Fastest combined count **20**. Smallest within 10% **20**. Pass winners 20 and 20.

## Review batch

| Active | Pass 1 | Pass 2 | Combined | Valid | Setup s | Peak | Swap MiB |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 20 | 68.72 | 51.63 | 58.96 | 40/40 | 5.81 | 20 | 93.0 |
| 24 | 74.37 | 65.22 | 69.49 | 48/48 | 7.19 | 24 | 0.0 |

Fastest combined count **24**. Smallest within 10% **24**. Pass winners 24 and 24.

## Review queue

| Active | Pass 1 | Pass 2 | Combined | Valid | Setup s | Peak | Swap MiB |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 20 | 31.24 | 101.40 | 47.76 | 80/80 | 6.03 | 20 | 8.9 |
| 24 | 28.76 | 107.72 | 45.40 | 80/80 | 8.98 | 24 | 227.9 |

Fastest combined count **20**. Smallest within 10% **20**. Pass winners 20 and 24.

## A shared setting

Under the original normal-pressure criterion, the fastest eligible Index group had 12 workers at 53.25 per minute.

Each number is the lower share of the fastest qualifying rate retained across the two named workloads. Only counts tested twice in both can compete. The initial and follow-up comparisons have different sets of eligible counts.

| Comparison | Active | Lower share |
| --- | ---: | ---: |
| Original | 12 | 34.0% |
| Original | 16 | 19.7% |
| Original | 24 | 54.1% |
| Review | 20 | 84.8% |
| Review | 24 | 95.1% |

Across the 33 runs, 733 of 734 outputs passed. The 48-worker run was exploratory. Only one run used it. The single pilot that exercised the collection procedure is excluded.

## Completion times and scheduling

Times include setup. The 90% column measures when that fraction of responses had arrived, including responses that later failed a format check. The last two columns are simulated, using the same observed task durations without startup or new contention. They compare waiting for a whole block with assigning the next task to the first free worker. These are not causal estimates.

| Work | Run | Active | 90% s | All s | Block replay s | Refill replay s |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Index | 1 | 4 | 7.78 | 7.78 | — | — |
| Index | 2 | 16 | 15.08 | 15.22 | — | — |
| Index | 3 | 2 | 6.81 | 6.81 | — | — |
| Index | 4 | 24 | 18.99 | 19.74 | — | — |
| Index | 5 | 8 | 26.04 | 26.05 | — | — |
| Index | 6 | 1 | 5.78 | 5.79 | — | — |
| Index | 7 | 32 | 50.57 | 52.52 | — | — |
| Index | 8 | 12 | 10.64 | 11.11 | — | — |
| Index | 9 | 12 | 13.95 | 15.93 | — | — |
| Index | 10 | 32 | 38.85 | 41.52 | — | — |
| Index | 11 | 1 | 6.60 | 6.60 | — | — |
| Index | 12 | 8 | 16.39 | 16.39 | — | — |
| Index | 13 | 24 | 18.25 | 19.36 | — | — |
| Index | 14 | 2 | 5.97 | 5.97 | — | — |
| Index | 15 | 16 | 13.61 | 15.80 | — | — |
| Index | 16 | 4 | 7.33 | 7.34 | — | — |
| Index | 17 | 48 | 94.45 | 95.18 | — | — |
| Test | 1 | 12 | 47.22 | 48.33 | 78.81 | 46.02 |
| Test | 2 | 20 | 13.11 | 15.88 | 13.90 | 11.51 |
| Test | 3 | 16 | 43.70 | 45.06 | 68.45 | 38.84 |
| Test | 4 | 24 | 15.12 | 16.33 | 15.11 | 10.34 |
| Test | 5 | 24 | 42.40 | 43.35 | 61.63 | 35.16 |
| Test | 6 | 16 | 117.99 | 119.07 | 113.87 | 112.73 |
| Test | 7 | 20 | 14.99 | 16.40 | 12.64 | 10.08 |
| Test | 8 | 12 | 45.23 | 46.53 | 74.78 | 44.67 |
| Review batch | 1 | 20 | 15.45 | 17.46 | — | — |
| Review batch | 2 | 24 | 18.45 | 19.36 | — | — |
| Review queue | 3 | 24 | 82.56 | 83.44 | 74.49 | 71.94 |
| Review queue | 4 | 20 | 74.49 | 76.83 | 70.68 | 70.63 |
| Review queue | 5 | 20 | 19.04 | 23.67 | 20.32 | 17.77 |
| Review queue | 6 | 24 | 19.47 | 22.28 | 17.39 | 15.77 |
| Review batch | 7 | 24 | 18.59 | 22.08 | — | — |
| Review batch | 8 | 20 | 17.30 | 23.24 | — | — |

* Test involved 96 handoffs. Median dispatch gap 0.495 ms.
* Review queue involved 72 handoffs. Median dispatch gap 0.431 ms.
