# Bounded concurrency for asynchronous I/O

Run independent I/O operations concurrently while limiting how many can wait, how many can run and how much work can start in each rolling window. The pool accepts arbitrary Python payloads, yields results as they finish and never repeats an ordinary failure. It backs off when an operation explicitly says it was declined and is safe to retry.

Use a **known fixed concurrency** when the resource has a stable, measured limit. Use **adaptive concurrency** when the safe width is unknown or changes, and the operation can signal overload. For very short operations with no waiting, a plain loop usually wins.

Everything here uses the Python 3.10+ standard library. The checks and benchmarks are local. Run these commands from this directory.

```sh
python3 -B check.py
python3 -B bench.py
python3 -B bench.py --mode virtual --max-attempts 8
python3 -B bench.py --mode lookup --json
python3 -B file_example.py
```

[The file example](file_example.py) computes SHA-256 digests for three temporary files by default. To process your own local files, supply explicit paths using `python3 -B file_example.py --workers 4 -- first.bin second.bin`. Each line of output is a JSON record with the original argument index. The example uses 256 KiB reads, detects common concurrent file changes and exits with status 1 on a file error. It cannot guarantee an atomic snapshot. Multiple concurrent reads may be slower on a single disk.

## Using the pool

The following complete example uses a short cooperative wait to stand in for an independent read. Replace `read` with an asynchronous operation. From the parent directory the same public names can be imported from `concurrency`.

```python
import asyncio
from scheduler import Controller, Job, Pool, Throttled


async def read(job):
    await asyncio.sleep(0.01)
    return job.payload.upper()


async def main():
    gate = Controller(operations=20, window=1.0, units=64, unit_window=1.0,
                      initial=2, maximum=8, slow_start=True)
    items = [b"apple", b"pear", b"fig", b"lemon"]
    jobs = (Job(str(i), data, cost=len(data), tenant=str(i % 2))
            for i, data in enumerate(items))
    async with Pool(read, gate, capacity=16, max_attempts=3) as pool:
        async for result in pool.results(jobs):
            print(result.job.key, result.unwrap())
    print(pool.stats)


asyncio.run(main())
```

* `Job(key, payload, cost=1, tenant="default")` uses nonempty strings for the label and tenant. Labels may repeat. A cost is a positive integer, for example a reserved byte count. A job larger than the entire unit window is rejected before submission.
* `await pool.submit(job)` waits for capacity and returns a future. Await the future to get an `Outcome`, or call its `cancel()` method on the event loop. Results expose `job`, `ok`, `value`, `error`, `attempts`, `submitted_at`, `started_at`, `finished_at` and `elapsed`. Calling `unwrap()` returns the value or raises the terminal exception.
* `pool.results(iterable)` lazily pulls a synchronous iterable. `pool.stream(async_iterable)` uses one producer so an idle source cannot block delivery of earlier results. Both yield in completion order. Wrap the iterator in `async with contextlib.aclosing(...)` if leaving early. The caller owns the input source and its cleanup.
* `capacity` bounds accepted jobs across ready, active and delayed states. Each result iterator also bounds its own unconsumed work and outputs by this value. Use a single iterator to bound intake from a long source. Creating a task per submission outside the pool can still consume unbounded memory.
* Each pool uses its own controller and a single event loop. Normal context exit drains work. An exception or `await pool.aclose(cancel=True)` requests cancellation and waits for cleanup. Running jobs retain their admission and queue slots until their coroutine actually stops. Operations must cooperate with cancellation. A blocked thread started by `asyncio.to_thread` may outlive its awaiting coroutine.
* Avoid waiting inside a job for other work in the same saturated pool. This can deadlock. Separate resources can use separate pools.

## Limits, fairness and retry behavior

[Controller](limits.py) takes independent optional limits `operations` and `units`. With both omitted it only enforces the concurrency limit and cooldown. The default `window` is 60 seconds and `unit_window` defaults to the same duration. A charge expires at its admission timestamp plus its window length. Quotas count dispatch times on the local monotonic clock. Actual arrival times at a resource can differ.

With `adaptive=True`, after a group of successes equal to the current concurrency limit the controller adds one slot, up to `maximum`. Optional `slow_start=True` initially adds one per success. The first throttle halves the limit with a minimum of one. Older in-flight attempts can extend the shared cooldown but cannot cause repeated cuts or grant stale growth credit. After a cut the controller uses additive growth. A lower limit affects future admissions and does not interrupt active jobs. With `adaptive=False` the width stays at `initial`.

* Raise `Throttled(retry_after=0.25)` only if repeating the operation is safe. The duration is in seconds from receipt. The pool waits at least that long and applies a shared exponential delay starting at `retry_delay`, doubling on consecutive declines for that job. `retry_cap` caps the local delay only. A longer explicit delay still wins. The controller also honors a final decline even when the job has exhausted `max_attempts`, which includes the first attempt.
* A delayed retry holds storage and releases its running slot. It rejoins its tenant's queue when due. All attempts are charged. A successful operation can report lower measured usage via `Pool(..., actual_cost=lambda job, value: len(value))`. Only unexpired reserved units can be refunded. A bad measurement fails the job without replay or refund. `stats.charged_units` counts gross reservations.
* Ordinary exceptions and optional per-attempt `timeout` are terminal. A cooperative operation may need more time to clean up after a timeout. A cancelled handle raises `asyncio.CancelledError`. The pool detaches the caught exception's top-level traceback to avoid retaining earlier payloads, especially with reused exceptions. Capture diagnostic traces inside the operation if needed. Caller-held payloads, exception attributes and chains can retain memory.
* [FairQueue](fair.py) rotates among admitted tenants. Each tenant has a FIFO queue and gets up to its positive integer weight in dispatches per turn. Set `weights={"batch": 1, "interactive": 3}` for a 1 to 3 split while both lanes stay backlogged and fit. The split counts jobs, regardless of cost. A head too large for the remaining budget can be passed by later tenants up to `max_bypass` times. At that point it blocks later turns until it fits or is cancelled. This limits starvation at the expense of occasional idle capacity. It cannot prioritize work still outside the pool.

## Reproducible comparisons

[bench.py](bench.py) compares the same seeded payloads and checks every successful result against direct computation. The default fixture uses 96 jobs, seed 17 and at most 12 attempts per job. Each checksum uses a tiny byte string. The simulated device waits for 16–24 ms per admitted attempt. It enforces operation and unit windows independently of the scheduler. A rejected start is uncharged by the device. The pool conservatively counts every attempt against its own limit.

* `serial` uses one coroutine. `workers16` shares the input iterator among 16 workers. Both retry declined work independently using the same backoff formula.
* `fixed16`, `adaptive` and `ramp` use the bounded pool, with 48 pending slots and at most 16 active jobs. The two adaptive policies start at four. Only `ramp` uses slow start. All three share cooldowns and are told the rolling budgets when present.
* The saturation case additionally gives `matched5` the exact device ceiling. This is a useful baseline when that information is available.

### Timer simulation

Run `python3 -B bench.py --mode virtual`. [virtual.py](virtual.py) runs the actual coroutines with a timer-only event loop. It skips waits, orders equal deadlines by insertion and excludes CPU and scheduling overhead. It is for deterministic simulations only. [mock.py](mock.py) generates repeatable latencies per job and admission number. Results apply to this fixture. Measure your actual device separately.

The following values are **virtual elapsed milliseconds** for a complete 96-job batch. Smaller is better. All listed methods completed every job.

| Workload | Serial | Workers 16 | Fixed 16 | Adaptive | Ramp | Matched 5 |
|---|---:|---:|---:|---:|---:|---:|
| Waiting only | 1882.00 | 131.17 | 131.17 | 233.33 | 156.79 | — |
| 10 starts per 62.5 ms and 23 units per 78.125 ms | 1882.00 | 919.12 | 789.15 | 804.78 | 804.78 | — |
| Hidden five-operation ceiling | 1882.00 | 1041.17 | 2054.13 | 470.45 | 489.81 | 387.24 |

On the hidden ceiling, adaptive scheduling reduced declines from 95 with ordinary workers to five. Knowing the ceiling in advance was faster still. On the open device, starting all 16 workers immediately was fastest. Under the two rolling budgets, fixed admission avoided all 190 declines seen by the independent workers. Lowering the attempt cap can leave jobs unfinished. The benchmark reports both successful and total jobs and suppresses the relative time ratio for incomplete batches.

### Measured local time

Run `python3 -B bench.py --mode wall --repeats 5` for real event-loop waits of 2–2.5 ms plus the checksum. `--mode overhead` measures an immediate coroutine returning its payload with no suspension. In this case a single worker can consume the entire iterator. The elapsed interval includes policy setup, dispatch and teardown. Fixture creation and output verification are outside the interval.

One local run on CPython 3.15.3 gave these **median wall-clock milliseconds** for 96 jobs over five repetitions.

| Workload | Serial | Workers 16 | Fixed 16 | Adaptive | Ramp |
|---|---:|---:|---:|---:|---:|
| Local waits | 272.259 | 15.815 | 17.103 | 31.700 | 23.058 |
| Immediate return | 0.022 | 0.107 | 2.414 | 2.978 | 2.140 |

Timing varies with machine load, timer resolution and runtime. Wakeups can be grouped, so timing ratios can exceed the number of workers. The figures demonstrate the cost of scheduling when an operation does no waiting. For the measured waits, ordinary workers ran faster than the adaptive policy. Choose the added controls when throttling or fairness matters.

Use `--json` for raw timing samples, `--jobs` to change the batch size and `--seed` to change the simulated jitter. The p95 column measures batch start to the 95th percentile of successful finishes. Wall-time rows take the median of each run's p95. This metric includes queueing.

### Rolling cost accounting

`python3 -B bench.py --mode lookup` runs a separate local algorithm benchmark. [lookup_bench.py](lookup_bench.py) compares a deque scan, a cumulative prefix array with lazy rebuilding and the controller's Fenwick tree on identical traces. It times admissions, completions, arbitrary refunds, rolling expirations and queries, then checks each delay and the final balance against an independent integer calculation. The ordinary trace probes near available capacity. The heavy trace asks when half to all active charges will expire.

The tree takes amortized constant time for ordinary admission and expiry. Refunds and blocked cumulative queries take logarithmic time beyond expiration work. Its extra bookkeeping can cost more than a scan on small or shallow queries. Tenant selection can inspect every ready tenant. Operation windows retain one expiry per live admission, and the unit ledger compacts old and fully refunded charges. The mock intentionally retains events and labels for inspection. It is separate from the production pool.

## Verification

[check.py](check.py) runs local differential tests, independent quota ledgers, exact timer cases, cancellation and weak-reference checks, synthetic file inputs, retry and fairness checks, and benchmark regressions. Use `python3 -B -W error check.py` for stricter checks. The implementation has been exercised on CPython 3.14 and 3.15. Python 3.10 syntax was checked separately. The timer harness uses the standard selector event loop and no external I/O. The pool itself works on the caller's running asyncio event loop.
