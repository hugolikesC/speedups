# Reproducible measurements

Median process CPU microseconds per full query, 11 shuffled rounds. Timings depend on the interpreter, workload and machine.

## Coverage

With 512 blocks and 4 orders the sharp deterministic factor is 7/2. The sharp expected factor is 45/17, mixing 22 initial positions.

| Hit | Best solo rank | Repeated probes | Atomic probes | Packed calls | Packed blocks charged |
|---|---:|---:|---:|---:|---:|
| front | 1 | 1 | 1 | 1 | 1 |
| second | 1 | 3 | 2 | 2 | 2 |
| recent | 1 | 2 | 3 | 3 | 3 |
| tight | 2 | 6 | 7 | 7 | 7 |
| shared | 3 | 12 | 9 | 9 | 9 |
| unlisted | 480 | 1917 | 480 | 31 | 512 |
| miss | 512 | 2045 | 512 | 31 | 512 |

Over every possible singleton hit, equally weighted, atomic work averages 256.50 blocks and packed work averages 300.24.

## Whole queries

| Case | native | linear | solo | repeat | atomic | guard | online | fresh | packed | draw |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| frames front | 0.04 | 0.54 | 2.42 | 0.51 | 0.52 | 0.52 | 0.92 | 11.10 | 0.56 | 4.34 |
| frames second | 13.27 | 30.93 | 0.99 | 0.99 | 0.76 | 1.22 | 1.80 | 11.24 | 0.80 | 4.27 |
| frames recent | 39.83 | 90.00 | 0.51 | 0.74 | 0.99 | 2.60 | 1.34 | 11.53 | 1.04 | 4.24 |
| frames tight | 40.08 | 90.60 | 0.76 | 1.67 | 1.93 | 2.77 | 2.71 | 12.97 | 2.00 | 5.01 |
| frames shared | 25.71 | 59.88 | 61.12 | 3.06 | 2.39 | 1.74 | 4.48 | 13.42 | 2.45 | 5.71 |
| frames unlisted | 48.50 | 111.25 | 111.50 | 438.00 | 111.25 | 53.89 | 61.57 | 67.14 | 53.44 | 58.62 |
| frames miss | 53.88 | 120.25 | 121.00 | 470.00 | 121.00 | 58.12 | 67.17 | 72.67 | 59.71 | 63.29 |
| stock front | 520.00 | 0.06 | 12.34 | 1.52 | 1.52 | 1.53 | 1.93 | 11.97 | 1.57 | 7.15 |
| stock second | 513.00 | 133.67 | 4.14 | 4.18 | 2.87 | 8.88 | 4.98 | 13.45 | 2.92 | 7.13 |
| stock recent | 527.00 | 404.00 | 1.53 | 2.90 | 4.24 | 19.57 | 3.46 | 14.97 | 4.27 | 7.24 |
| stock tight | 526.00 | 407.00 | 2.84 | 8.35 | 9.88 | 19.84 | 8.16 | 21.37 | 9.69 | 11.22 |
| stock shared | 541.00 | 279.00 | 373.00 | 16.61 | 12.76 | 13.58 | 14.88 | 24.20 | 12.87 | 15.03 |
| stock unlisted | 518.00 | 500.00 | 664.00 | 2582.00 | 662.00 | 537.00 | 678.00 | 688.00 | 678.00 | 682.00 |
| stock miss | 519.00 | 536.00 | 706.00 | 2755.00 | 706.00 | 539.00 | 688.00 | 691.00 | 678.00 | 683.00 |

## Peak additional bytes on a miss

| Case | native | guard | online | fresh | packed | draw |
|---|---:|---:|---:|---:|---:|---:|
| frames | 0 | 1064 | 5120 | 6544 | 1064 | 1688 |
| stock | 48 | 5680 | 130840 | 133576 | 128616 | 129184 |

## Construction

Generated hints are ready before timing. Separate traced allocations in bytes.

| Result | CPU µs | Live | Peak |
|---|---:|---:|---:|
| 512 guard | 1.78 | 904 | 1216 |
| 512 plan | 10.71 | 4848 | 6544 |
| 512 packed | 13.39 | 4712 | 6544 |
| 512 lottery | 36.09 | 9344 | 9920 |
| 4096 sparse packed | 13.61 | 4880 | 6576 |
| 4096 dense packed | 2631.00 | 493736 | 743856 |
| 4096 dense zip | 594.00 | 43968 | 224440 |
| 10^12 sparse packed | 18.04 | 6576 | 8168 |
