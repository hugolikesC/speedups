# Full-reply time and traced allocation

CPython 3.13.18 on Darwin arm64, git version 2.56.0. The [protocol](PLAN.md) counts launch, one complete reply per commit, and shutdown. Each cell takes a median over eight measured sessions. One earlier pass is excluded. All times are milliseconds.

## Whole session

The first five rows use eight requests each. The project windows use sixteen. The final two columns divide the tree median by the new worker median. Values below 1 mean the new worker took longer.

| History and task | memory | tree | stream | fused | Tree / stream | Tree / fused |
|---|---:|---:|---:|---:|---:|---:|
| metadata structure | 389.03 | 196.75 | 188.04 | 188.50 | 1.046× | 1.044× |
| metadata lines | 388.51 | 185.44 | 185.90 | 184.81 | 0.998× | 1.003× |
| directories structure | 324.71 | 258.81 | 263.62 | 264.59 | 0.982× | 0.978× |
| directories lines | 327.52 | 269.66 | 269.25 | 265.51 | 1.002× | 1.016× |
| transfer lines | 2,026.48 | 2,226.93 | 2,172.75 | 2,270.39 | 1.025× | 0.981× |
| requests structure | 590.84 | 174.20 | 186.30 | 177.58 | 0.935× | 0.981× |
| requests lines | 489.79 | 96.40 | 98.71 | 104.98 | 0.977× | 0.918× |
| flask structure | 586.74 | 199.97 | 193.78 | 215.68 | 1.032× | 0.927× |
| flask lines | 370.99 | 98.64 | 96.02 | 96.57 | 1.027× | 1.021× |
| pytest structure | 855.60 | 483.43 | 488.39 | 475.08 | 0.990× | 1.018× |
| pytest lines | 420.77 | 113.34 | 115.55 | 112.90 | 0.981× | 1.004× |
| speedups structure | 1,575.98 | 1,015.08 | 1,056.01 | 961.41 | 0.961× | 1.056× |
| speedups lines | 747.43 | 241.69 | 230.59 | 255.23 | 1.048× | 0.947× |

## First reply, including launch

| History and task | memory | tree | stream | fused |
|---|---:|---:|---:|---:|
| metadata structure | 117.85 | 106.32 | 107.04 | 102.99 |
| metadata lines | 112.66 | 103.19 | 104.80 | 103.32 |
| directories structure | 106.36 | 107.50 | 113.29 | 116.52 |
| directories lines | 112.73 | 117.00 | 117.29 | 111.99 |
| transfer lines | 311.85 | 373.22 | 358.40 | 356.24 |
| requests structure | 146.19 | 130.03 | 136.04 | 128.86 |
| requests lines | 103.72 | 86.33 | 88.66 | 90.04 |
| flask structure | 164.44 | 148.79 | 143.63 | 156.60 |
| flask lines | 93.69 | 88.07 | 84.26 | 86.48 |
| pytest structure | 333.71 | 324.97 | 323.53 | 321.51 |
| pytest lines | 104.99 | 94.39 | 97.74 | 97.23 |
| speedups structure | 853.75 | 888.51 | 930.86 | 863.33 |
| speedups lines | 187.55 | 184.80 | 175.13 | 173.51 |

## Faster whole sessions out of eight

Compare workers within a round on the same history. Repeated rounds share the machine, input and filesystem caches.

| History and task | Tree over memory | Stream over tree | Fused over tree |
|---|---:|---:|---:|
| metadata structure | 8 | 4 | 5 |
| metadata lines | 8 | 4 | 5 |
| directories structure | 8 | 4 | 2 |
| directories lines | 7 | 3 | 5 |
| transfer lines | 0 | 7 | 5 |
| requests structure | 8 | 2 | 3 |
| requests lines | 8 | 5 | 2 |
| flask structure | 8 | 4 | 4 |
| flask lines | 8 | 6 | 4 |
| pytest structure | 8 | 4 | 7 |
| pytest lines | 8 | 3 | 5 |
| speedups structure | 8 | 3 | 7 |
| speedups lines | 8 | 4 | 3 |

## Separate traced runs on the transfer history

Peak traced Python bytes during eight requests, processing 32 × 4 MiB each time. Includes worker cleanup. Excludes startup, Git's allocations, OS buffers and the parent. These numbers measure Python allocations in the worker, so they cannot establish a process-wide or system-wide memory reduction.

| Method | Run 1 | Run 2 | Run 3 | Median MiB | Tree / method |
|---|---:|---:|---:|---:|---:|
| memory | 8,441,901 | 8,441,901 | 8,441,901 | 8.051 | 15.90× |
| tree | 134,251,116 | 134,251,116 | 134,251,116 | 128.032 | 1.00× |
| stream | 4,227,886 | 4,227,886 | 4,227,886 | 4.032 | 31.75× |
| fused | 4,241,312 | 4,241,312 | 4,241,312 | 4.045 | 31.65× |

Recorded [worker clocks](results.json), [allocation peaks](peaks.json), [stress inputs](fixtures.json) and [source digests](sources.json).
