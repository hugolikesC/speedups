# Order planning and isolated expected-factor timings

Python 3.13.18, Darwin arm64. The [protocol](ORDER_ONLY.md) measures medians of 24 complete calls on the 338-file priority fixture. Every complete method returned the same order and deterministic factor 48351/2305 at cap 11/10.

Operation | Wall µs | Full / method | Illustrative sweeps
---|---:|---:|---:
protect | 12,011.08 | 1.00× | 55
protect_fast | 11,109.85 | 1.08× | 51
helpers | 474.48 | 25.31× | 3
plan | 406.71 | 29.53× | 2
prepare | 278.65 | — | —
prepared | 126.71 | — | —

The sweep estimates divide the present planner cost by a 221.187 µs difference from the earlier warm search experiment. They exclude tuple installation and assume unchanged savings. Preparation and subsequent cap requests are separate operations. The helper baseline reuses the original fixed scan and event merge.

## Factor and witness only

Both routines receive the same validated and ranked inputs. Timings include their own internal sorting, all feasibility work and witness creation. The ratio divides jump time by binary time. Values above one favor the binary solver. Each median uses eight calls.

Input | Jump scans | Binary scans | Jump µs | Binary µs | Ratio | Binary wins
---|---:|---:|---:|---:|---:|---:
archive | 9 | 9 | 1,882.81 | 968.25 | 1.945× | 8/8
ascending-128 | 1 | 1 | 59.15 | 46.37 | 1.275× | 8/8
opposite-128 | 7 | 7 | 420.58 | 188.81 | 2.228× | 8/8
sharp-2 | 3 | 2 | 7.52 | 4.85 | 1.549× | 8/8
sharp-8 | 9 | 4 | 53.77 | 16.52 | 3.255× | 8/8
sharp-32 | 33 | 6 | 778.35 | 101.15 | 7.695× | 8/8
sharp-128 | 129 | 8 | 17,784.31 | 795.02 | 22.370× | 8/8
sharp-512 | 513 | 10 | 1,601,018.90 | 26,149.88 | 61.225× | 8/8

The sharp family deliberately requires one more jump scan than its job count. Its costs grow exponentially. This is a stress test. A scan can exit early, and fewer scans need not reduce elapsed time.
