# Should this batch use threads?

When every input is different, caching may save no work. A second option is to process independent jobs concurrently. Some native functions can use multiple CPU cores from Python threads. Ordinary Python arithmetic often cannot. This experiment uses the jobs themselves to test whether threads help, keeps every answer and never runs a job twice to time it.

## How the decision works

`ThreadMap` starts in the calling thread. Small batches finish there. For larger batches the first 4–16 jobs estimate the cost of one call and how much time remains. If the prefix looks cheap, one more serial sample can reveal a change. The operation skips pool creation if the sample still costs under 2.5 microseconds per job or projects under 7 milliseconds of remaining work.

For costlier batches it compares three fresh groups of equal size. The first runs in parallel, including any pool startup. The second runs serially and the third in parallel again. The faster parallel group must show over 15% higher throughput, with sufficient projected savings to cover excess time in the slower group. The remaining positions run serially or in up to four parallel groups. These thresholds are heuristics.

The caller processes the first part of each parallel group. Helpers handle adjacent, disjoint parts. Reading their answers in input order keeps the output identical to a serial map for independent, deterministic jobs. Even equal inputs are evaluated separately. There are exactly n calls for n positions on success and at most n on failure. No failed work is resubmitted. Later positions in the current group may already have run when an earlier position fails. Use thread-safe callbacks on stable inputs without ordering dependencies.

## Measured results

On macOS arm64 with CPython 3.13.18, seven shuffled trials gave these median times in milliseconds. Cold adaptive times include making the operation and starting and joining any helpers. The two-worker budget includes the caller. The last column gives the fastest measured cold control, including direct map, a fixed pool, a pool with smaller chunks and a caller-assisted split.

| Distinct jobs | Direct | Adaptive | Best control |
| --- | ---: | ---: | ---: |
| 256 Python integer loops | 24.949 | 25.522 | 24.949 |
| 160 SHA-256 blocks of 256 KiB | 16.458 | 9.404 | 8.675 |
| 96 zlib blocks of 32 KiB | 34.042 | 18.864 | 17.258 |
| 16 cheap calls then 80 zlib | 28.054 | 17.250 | 16.138 |
| 48 cheap calls then 48 zlib | 16.958 | 16.998 | 8.814 |

Large hash and compression batches ran 1.75× and 1.80× as fast as direct map. With three workers the gains rose to 2.24× and 2.42×. A fixed schedule still won on both uniform workloads. A warmed two-worker pool brought adaptive times to 9.447 and 18.884 ms. Importing the module in the two-worker run took another 24.1 ms, excluded from all batch times.

Five trials on Python 3.15.3 with two workers gave cold gains of 1.71× for hashing and 1.74× for compression. Results vary with hardware, library builds and background load. Every answer was checked against a serial list comprehension.

Eight trivial absolute values took 2.21 microseconds with a fresh adaptive operation versus 0.50 directly. A long cheap prefix hid expensive work from both samples. For known jobs, prefer a fixed schedule measured on your own machine. This experiment is most useful when the workload can vary and the caller can safely opt into concurrency.

## Check it locally

Use Python 3.10 or newer and the standard library. Run `python3 -B check.py` and `python3 -B bench.py --smoke`. The tests cover 2,115 scheduling cases, 160 failure positions and 968 cases where a callback raises `StopIteration`. A length check turns silent truncation by Python map into an explicit error. For the larger measurements use `python3 -B bench.py --workers 2 --trials 7` and repeat with three workers. The README describes the controls and the JSON reports preserve individual times and decisions.