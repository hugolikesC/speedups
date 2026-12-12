# Order planning and isolated expected-factor timings

Python 3.10.22, Darwin arm64. The [protocol](ORDER_ONLY.md) measures medians of 24 complete calls on the 338-file priority fixture. Every complete method returned the same order and deterministic factor 48351/2305 at cap 11/10.

Operation | Wall µs | Full / method | Illustrative sweeps
---|---:|---:|---:
protect | 14,214.73 | 1.00× | 65
protect_fast | 13,277.46 | 1.07× | 61
helpers | 556.02 | 25.57× | 3
plan | 476.85 | 29.81× | 3
prepare | 329.21 | — | —
prepared | 143.42 | — | —

The sweep estimates divide the present planner cost by a 221.187 µs difference from the earlier warm search experiment. They exclude tuple installation and assume unchanged savings. Preparation and subsequent cap requests are separate operations. The helper baseline reuses the original fixed scan and event merge.

## Factor and witness only

Both routines receive the same validated and ranked inputs. Timings include their own internal sorting, all feasibility work and witness creation. The ratio divides jump time by binary time. Values above one favor the binary solver. Each median uses eight calls.

Input | Jump scans | Binary scans | Jump µs | Binary µs | Ratio | Binary wins
---|---:|---:|---:|---:|---:|---:
archive | 9 | 9 | 2,019.08 | 1,018.54 | 1.982× | 8/8
ascending-128 | 1 | 1 | 72.52 | 57.27 | 1.266× | 8/8
opposite-128 | 7 | 7 | 502.98 | 222.50 | 2.261× | 8/8
sharp-2 | 3 | 2 | 8.92 | 5.62 | 1.585× | 8/8
sharp-8 | 9 | 4 | 59.12 | 17.31 | 3.415× | 8/8
sharp-32 | 33 | 6 | 814.29 | 98.02 | 8.307× | 8/8
sharp-128 | 129 | 8 | 19,345.08 | 805.08 | 24.029× | 8/8
sharp-512 | 513 | 10 | 1,514,389.83 | 24,434.42 | 61.978× | 8/8

The sharp family deliberately requires one more jump scan than its job count. Its costs grow exponentially. This is a stress test. A scan can exit early, and fewer scans need not reduce elapsed time.
