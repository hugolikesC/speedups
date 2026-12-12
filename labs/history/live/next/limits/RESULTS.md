# Small buffers and fewer directory reads

CPython 3.13.18, Darwin arm64, git version 2.56.0. Each timed case includes startup, a full response after every request and shutdown. One warm pass precedes eight balanced rounds. This is a [follow-up](PLAN.md) on known inputs. The transfer history has 256 distinct four-MiB files across eight commits. The remaining generated histories also have eight requests. Each project history has sixteen.

## Memory on the 1 GiB transfer

Three fresh sessions per method, separate from timing. Tracing measures Python allocations from the first input through cleanup. The independent resident measurements include the interpreter and startup. The worker and its Git children can peak at different instants. Keep the columns separate. These figures do not measure aggregate system memory.

| Worker | Peak traced bytes | Worker peak MiB | Git child peak MiB |
|---|---:|---:|---:|
| memory | — | 28.375 | 9.844 |
| tree | 134,251,116 | 149.531 | 12.953 |
| stream | — | 24.547 | 12.938 |
| chunks | 96,838 | 20.734 | 12.938 |
| delta | 4,222,509 | 24.594 | 12.906 |
| combined | 144,973 | 20.609 | 12.938 |

Medians of the high-water marks. The [previous trace](../RESULTS.md) covers the two blank cells in separate runs. The [resident probe](resident.py) checks the units by touching 64 MiB in a separate interpreter.

## Line, byte and tab counts

Whole-session medians in milliseconds. The final column divides the tree median by the last method's median. Below 1 means that method lost.

| History | tree | chunks | delta | combined | Tree / combined |
|---|---:|---:|---:|---:|---:|
| metadata | 185.55 | 192.98 | 139.58 | 138.23 | 1.342× |
| directories | 268.63 | 265.27 | 159.91 | 161.80 | 1.660× |
| transfer | 2,327.32 | 2,188.52 | 2,197.20 | 2,257.75 | 1.031× |
| requests | 95.31 | 94.37 | 107.75 | 103.55 | 0.920× |
| flask | 95.77 | 96.80 | 102.30 | 107.33 | 0.892× |
| pytest | 117.16 | 116.04 | 120.71 | 129.11 | 0.907× |
| speedups | 222.01 | 225.40 | 208.90 | 213.60 | 1.039× |

First-reply medians in milliseconds, including worker startup.

| History | tree | chunks | delta | combined |
|---|---:|---:|---:|---:|
| metadata | 103.68 | 109.42 | 107.89 | 109.25 |
| directories | 118.33 | 113.07 | 112.15 | 113.59 |
| transfer | 375.53 | 359.46 | 378.57 | 378.00 |
| requests | 85.81 | 85.10 | 97.27 | 93.74 |
| flask | 85.44 | 85.84 | 89.41 | 96.47 |
| pytest | 98.14 | 97.02 | 103.80 | 112.86 |
| speedups | 174.20 | 168.32 | 162.45 | 171.95 |

Faster whole sessions than tree out of eight, paired within each round.

| History | chunks | delta | combined |
|---|---:|---:|---:|
| metadata | 3 | 8 | 8 |
| directories | 5 | 8 | 8 |
| transfer | 7 | 6 | 6 |
| requests | 5 | 0 | 1 |
| flask | 2 | 1 | 1 |
| pytest | 6 | 3 | 2 |
| speedups | 4 | 7 | 5 |

## Python outlines

Whole-session medians in milliseconds. The final column divides the tree median by the last method's median. Below 1 means that method lost.

| History | tree | fused | delta | cached | Tree / cached |
|---|---:|---:|---:|---:|---:|
| metadata | 199.43 | 190.57 | 146.27 | 146.36 | 1.363× |
| directories | 270.71 | 277.32 | 159.95 | 158.83 | 1.704× |
| requests | 163.67 | 155.27 | 176.58 | 177.93 | 0.920× |
| flask | 182.60 | 166.74 | 209.94 | 196.14 | 0.931× |
| pytest | 475.44 | 467.64 | 484.68 | 480.64 | 0.989× |
| speedups | 1,034.97 | 933.79 | 935.80 | 929.82 | 1.113× |

First-reply medians in milliseconds, including worker startup.

| History | tree | fused | delta | cached |
|---|---:|---:|---:|---:|
| metadata | 108.54 | 106.29 | 115.39 | 114.30 |
| directories | 118.28 | 121.24 | 111.62 | 110.81 |
| requests | 124.96 | 117.91 | 136.68 | 139.75 |
| flask | 137.95 | 125.06 | 159.09 | 150.83 |
| pytest | 318.59 | 319.75 | 329.90 | 335.45 |
| speedups | 904.61 | 839.18 | 825.36 | 843.09 |

Faster whole sessions than tree out of eight, paired within each round.

| History | fused | delta | cached |
|---|---:|---:|---:|
| metadata | 4 | 8 | 8 |
| directories | 3 | 8 | 8 |
| requests | 4 | 2 | 1 |
| flask | 7 | 1 | 2 |
| pytest | 6 | 2 | 2 |
| speedups | 8 | 7 | 7 |

Raw records include [catalog](catalog.json), [large](large.json), [web](web.json), [code](code.json), [self](self.json), [traced allocations](trace.json) and [resident memory](resident.json).
