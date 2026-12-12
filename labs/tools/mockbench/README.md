# Delayed local task fixtures

This Python 3.10+ standard-library package measures scheduling overhead, duplicate elimination and load balance for independent, deterministic functions. Every call computes a short string locally. Positive delays use `time.sleep` to simulate blocked workers. No external service or network is involved.

From the parent directory, run the tests and an example comparison with the following commands.

~~~sh
python3 -B -m unittest -v mockbench.test_mockbench
python3 -B - <<'PY'
from time import perf_counter
from mockbench import MockTools, expected, parallel, sequential, workloads

for name, batch in workloads().items():
    reference = expected(batch)
    for run in (sequential, parallel):
        tasks = MockTools(scale=1.0)
        start = perf_counter()
        output = run(batch, tasks)
        elapsed_ms = (perf_counter() - start) * 1000
        assert output == reference
        print(name, run.__name__, round(elapsed_ms, 2), tasks.stats())
PY
~~~

## Interface

* `Request(tool: str, key: int)` is frozen and hashable. The function name must be `lookup`, `count` or `render`. The integer index must be nonnegative. Equal requests in a workload have distinct identities. The same integer index can correspond to different functions.
* `workloads()` returns a fresh dictionary of immutable request tuples. `latency_ms(request)` gives the unscaled delay. `expected(requests)` returns an ordered tuple of frozen `Result(tool, key, value)` records, including duplicates, with no sleeps or counters.
* `MockTools(scale=1.0).call(request)` returns one result and records one physical invocation. Use a fresh instance per trial. The finite nonnegative scale multiplies every requested delay. Scale zero skips all sleeps while retaining lock and function overhead.
* `tasks.stats()` returns a frozen `Stats(calls, peak_active, tool_ms)` snapshot. Counters are protected by a lock. The first field counts invocations started and the second records the largest observed number simultaneously inside `call`. The final field sums all requested sleeps in scaled milliseconds, including overlapping delays. Use a monotonic wall timer separately to measure elapsed time.
* `sequential(requests, tasks)` calls every function once per input position in order. `parallel(requests, tasks, workers=4)` submits every position to a fresh bounded thread pool and preserves input order. Neither baseline removes repeated requests. An empty batch uses no workers. Pool startup and shutdown are included when the parallel function is timed.

## Exact workload totals

| Batch | Positions | Distinct requests | All requested ms | Once per distinct request, ms |
|---|---:|---:|---:|---:|
| unique | 12 | 12 | 50 | 50 |
| mixed | 16 | 9 | 65 | 38 |
| repeated | 20 | 4 | 80 | 16 |
| skewed | 7 | 7 | 30 | 30 |
| empty | 0 | 0 | 0 | 0 |

Amounts assume scale 1. The seven independent delays in `skewed` are 3, 3, 3, 3, 5, 5, 8 milliseconds in input order. With four equally fast workers and no overhead, first-available scheduling finishes at 11 ms. Scheduling the longest jobs first finishes at 8 ms, which is optimal because the longest single job lasts 8 ms. An implementation that reorders dispatch must restore result order.

A single small run is a functional check. For timing evidence repeat trials with varied execution order, use identical worker caps and compare against both baselines. Include the zero-delay case to quantify overhead. Actual elapsed times and overlap depend on OS scheduling. These artificial waits describe blocked local tasks and support no throughput estimate for an external system.
