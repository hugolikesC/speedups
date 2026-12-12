# Order planning and isolated expected-factor timings

Python 3.15.3, Darwin arm64. The [protocol](ORDER_ONLY.md) measures medians of 24 complete calls on the 338-file priority fixture. Every complete method returned the same order and deterministic factor 48351/2305 at cap 11/10.

Operation | Wall µs | Full / method | Illustrative sweeps
---|---:|---:|---:
protect | 12,484.94 | 1.00× | 57
protect_fast | 11,466.75 | 1.09× | 52
helpers | 386.90 | 32.27× | 2
plan | 311.85 | 40.03× | 2
prepare | 192.77 | — | —
prepared | 117.60 | — | —

The sweep estimates divide the present planner cost by a 221.187 µs difference from the earlier warm search experiment. They exclude tuple installation and assume unchanged savings. Preparation and subsequent cap requests are separate operations. The helper baseline reuses the original fixed scan and event merge.

## Factor and witness only

Both routines receive the same validated and ranked inputs. Timings include their own internal sorting, all feasibility work and witness creation. The ratio divides jump time by binary time. Values above one favor the binary solver. Each median uses eight calls.

Input | Jump scans | Binary scans | Jump µs | Binary µs | Ratio | Binary wins
---|---:|---:|---:|---:|---:|---:
archive | 9 | 9 | 2,174.77 | 1,131.54 | 1.922× | 8/8
ascending-128 | 1 | 1 | 61.62 | 42.81 | 1.439× | 8/8
opposite-128 | 7 | 7 | 419.67 | 184.10 | 2.280× | 8/8
sharp-2 | 3 | 2 | 7.44 | 4.83 | 1.539× | 8/8
sharp-8 | 9 | 4 | 55.08 | 16.08 | 3.425× | 8/8
sharp-32 | 33 | 6 | 903.46 | 117.15 | 7.712× | 8/8
sharp-128 | 129 | 8 | 20,230.40 | 887.71 | 22.789× | 8/8
sharp-512 | 513 | 10 | 1,610,949.31 | 26,649.98 | 60.448× | 8/8

The sharp family deliberately requires one more jump scan than its job count. Its costs grow exponentially. This is a stress test. A scan can exit early, and fewer scans need not reduce elapsed time.
