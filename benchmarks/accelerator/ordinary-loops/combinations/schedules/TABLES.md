# Repeating schedules at two cycle lengths

Both arithmetic paths count nearly one quadrillion seconds. Short and long refer to the common cycle of the two labels. Each row sums 24 three-sample medians in milliseconds. The prototype visits intervals of the slower display. A gain requires a ratio of at least 1.10 before rounding on both passes. Wins, ties and losses compare the new calculation to that prototype.

| Python | Cycle | Pass | Prototype ms | New ms | Ratio | Gain | W/T/L | Minimum |
| --- | --- | ---: | ---: | ---: | ---: | --- | --- | --- |
| 3.13.18 | short | 1 | 0.09450 | 0.20296 | 0.4656× | No | 2/0/22 | 0.1494× (V) |
| 3.13.18 | short | 2 | 0.08575 | 0.18913 | 0.4534× | No | 3/0/21 | 0.1209× (AN) |
| 3.13.18 | long | 1 | 678.17566 | 0.28292 | 2397.0835× | Yes | 24/0/0 | 744.9863× (CO) |
| 3.13.18 | long | 2 | 682.31970 | 0.23542 | 2898.3451× | Yes | 24/0/0 | 1442.5863× (BD) |
| 3.15.3 | short | 1 | 0.08866 | 0.20904 | 0.4241× | No | 2/0/22 | 0.1408× (BT) |
| 3.15.3 | short | 2 | 0.08471 | 0.21516 | 0.3937× | No | 2/0/22 | 0.1000× (AN) |
| 3.15.3 | long | 1 | 612.84621 | 0.26708 | 2294.5823× | Yes | 24/0/0 | 1464.9465× (BP) |
| 3.15.3 | long | 2 | 621.14933 | 0.28050 | 2214.4124× | Yes | 24/0/0 | 756.8041× (AS) |

## First call on large supplied examples

These calls build a fresh wrapper with imports ready. They include finding the function, checking the inputs and returning an answer. Times are microseconds. The two passes use the first and second cases over 100 billion positions in each example file. Each column reports the distribution of per-job medians. No literal loop was timed on these inputs.

| Python | Pass | Fastest | Median | Slowest | Total |
| --- | ---: | ---: | ---: | ---: | ---: |
| 3.13.18 | 1 | 260.75 | 340.33 | 3550.00 | 11718.00 |
| 3.13.18 | 2 | 261.38 | 331.27 | 408.12 | 7995.33 |
| 3.15.3 | 1 | 261.08 | 354.21 | 540.92 | 8572.63 |
| 3.15.3 | 2 | 257.04 | 352.60 | 419.62 | 8459.75 |
