# One-pass thread selection for independent jobs

See [the measured summary](SUMMARY.md) for a short overview.

Use this as an **opt-in experiment** when a finite batch has no useful repeated
work and some calls might run concurrently in native code. If you already know
that large uniform jobs scale across threads, a fixed chunked pool was faster
on this machine. For ordinary Python loops and small lists, use direct map.

~~~python
from hashlib import sha256
from threadmap import ThreadMap

op = ThreadMap(lambda block: sha256(block).digest(), workers=2)
blocks = [i.to_bytes(4, "little") * 65536 for i in range(160)]
answers = op(blocks)
print(op.last)
~~~

`workers` is an integer from 1 through 8 and includes the caller. Pass
`executor=pool` to reuse a dedicated `ThreadPoolExecutor` with at least
`workers - 1` available helpers. Invoke from outside that pool. A supplied
pool stays open. Each operation owns and closes any pool it creates.
Use a separate operation instance per caller to keep `last` unambiguous.
There is no cache, hash key, sampling replay or persistent timing model.

## Scheduling

1. With one worker or fewer than `max(32, 12*workers + 4)` inputs, map directly.
   Otherwise time 4–16 serial jobs. If the sample averages below 2.5 µs or
   projects less than 7 ms of remaining work, try at most one more serial
   sample, up to 128 new jobs and at most one quarter of the input reached.
   If still cheap, continue serially without creating a pool.
2. Try three **disjoint** equal-sized groups in sequence. Run the first in
   parallel, the second serially and the third in parallel. The first parallel
   time includes pool construction when needed. Each group aims for 1.6 ms
   of serial work and uses at most one twelfth of the jobs after the prefix.
3. Use the observed serial group time as a baseline, capped at 1.25 times
   the prefix's estimated time for that group unless the prefix required
   a second sample. Select a threaded tail when the better parallel group
   achieved over 15% greater throughput and projected savings cover excess
   time in the slower group. This is a noisy heuristic. The remaining work
   runs directly or in at most four parallel groups.

`last.policy` is `direct`, `serial-tail` or `threads`. A serial tail still
paid for two real parallel groups. `wave_jobs` counts jobs in all parallel
groups, including the ones assigned to the caller. The stats describe the
last successful call. Failures leave them unchanged.

## What is guaranteed

Require independent, deterministic, terminating, thread-safe jobs on stable
inputs. Do not rely on call order, shared mutable state, thread identity or
thread-local settings. Finite iterables other than plain lists and tuples are
materialized before evaluation.

The serial prefix consumes its iterator once. Every subsequent group starts
at the previous group's exclusive end. Inside a group of N jobs, subintervals
of width `ceil(N / workers)`, with the last shortened as needed, partition the
group in input order. The caller runs the first subinterval. At most
`workers - 1` helpers receive the rest. Each subinterval maps its inputs in
order exactly once. Concatenation in subinterval order and then group order
therefore returns precisely the ordered values of serial map. Over n positions
there are exactly n calls on success, including separate calls for equal
values. There are at most `6 * (workers - 1)` submissions and at most
`workers` concurrent callback invocations per operation.

On a callback failure there are at most n invocations and at most one per
position. Futures are read in input order. A failure cancels pending helpers,
waits for running work and propagates the earliest failing position's exception.
Nothing is resubmitted. No new group starts. Later positions **in the same
group** can already have executed. Normal serial side-effect semantics are
therefore unsuitable. A callback raising `StopIteration` would silently
truncate Python map, so a length check turns this into `RuntimeError`.
These guarantees assume a working executor and no outside interruption.

## Reproduce the measurements

Use Python 3.10 or newer. No packages, compiler or network access are required.
From this directory, run the checks and a quick four-fixture smoke test.

~~~sh
python3 -B check.py
python3 -B bench.py --smoke
~~~

The smoke run uses one timed repetition after a warm-up. For full runs use
the following commands, redirecting JSON to new files if desired.

~~~sh
python3 -B bench.py --workers 2 --trials 7
python3 -B bench.py --workers 3 --trials 7
~~~

The stored `timings-2.json` and `timings-3.json` use these arguments with
CPython 3.13.18. `timings-315.json` uses `--workers 2 --trials 5` on 3.15.3.
All three include individual times and every scheduling decision. Tests force
all paths with a controlled clock and real threads. They cover 2,115 schedule
cases, a fault at each of 160 positions, concurrent faults, equal values,
clipped last groups and bounded execution. A further 968 cases check that
callback `StopIteration` cannot silently truncate a direct or chunked result.
These include the comparison kernels. Returning an exception object as data
is legal and tested separately.

## Measurements

The table gives wall-clock medians in milliseconds across seven shuffled
trials after one warm-up on CPython 3.13.18, macOS arm64. Each workload contains
distinct inputs. Every answer was checked against a serial list comprehension.
Timings exclude fixture creation and these checks. The direct control uses
`list(map(...))` with a result-length guard against silent truncation.

Cold adaptive runs include constructing the operation and starting and joining
its helpers. Warm runs reuse an already started executor. Fixed controls use
one chunk per worker, four chunks per worker or one caller-assisted group.
Each is measured with a fresh or persistent pool. The best control columns
also allow direct map. There are two total workers in this table.

| Jobs | Direct | Adaptive cold | Best cold control | Adaptive warm | Best warm control |
| --- | ---: | ---: | ---: | ---: | ---: |
| 8 absolute values | 0.00050 | 0.00221 | 0.00050 | 0.00104 | 0.00050 |
| 100,000 absolute values | 1.228 | 1.239 | 1.228 | 1.241 | 1.228 |
| 256 Python integer loops | 24.949 | 25.522 | 24.949 | 25.048 | 24.949 |
| 8 SHA-256 jobs, 256 KiB | 0.815 | 0.809 | 0.488 | 0.825 | 0.438 |
| 160 SHA-256 jobs, 256 KiB | 16.458 | 9.404 | 8.675 | 9.447 | 8.391 |
| 96 zlib jobs, 32 KiB | 34.042 | 18.864 | 17.258 | 18.884 | 17.467 |
| 16 cheap then 80 zlib | 28.054 | 17.250 | 16.138 | 17.115 | 15.979 |
| 48 cheap then 48 zlib | 16.958 | 16.998 | 8.814 | 16.908 | 8.958 |
| 16 zlib then 80 cheap | 5.870 | 4.425 | 4.305 | 4.345 | 4.227 |

The fresh process imported `threadmap` and its dependencies in 24.1 ms.
Starting and stopping the persistent two-worker pool took median 0.152 and
0.047 ms separately. These costs sit outside the warm batch times.
The benchmark reuses fixture data. Cold means a newly created executor
when needed, with the Python process and libraries already running.

The two-worker selector achieved 1.75× direct throughput on large hash batches
and 1.80× on compression including fresh pool costs. Three workers gave 2.24×
and 2.42× respectively, while their best fixed cold schedules still won.
In five two-worker trials on Python 3.15.3, cold gains were 1.71× and 1.74×.
Eight trivial jobs lost in every configuration. A late change after 48 cheap
jobs hid all costly work from both samples. No finite prefix certifies the
unseen tail, and scheduling noise sometimes led to a threaded Python loop.
Choose the simple fixed strategies when the job type is known. Loading the
experiment only on explicit request keeps its import cost away from others.
