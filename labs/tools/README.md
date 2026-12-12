# Parallel function batches with exact reuse

Run independent operations in a bounded thread pool, start dependent work as soon as its inputs are ready, and compute duplicate pure requests once. Return one result per submitted job in the original order. A state-changing operation waits for earlier work and clears the reuse table.

This is general-purpose Python 3.10+ code with no third-party dependency. The included examples and benchmarks run entirely in memory.

## Try it

From this directory run

~~~sh
python3 -B check.py
python3 -B -m mockbench.example
python3 -B bench.py --repeat 5 --workers 4
~~~

The [inventory example](mockbench/example.py) treats local functions as GET and POST handlers. Two reads share an inventory snapshot. A calculation uses both product counts, a reservation changes the snapshot, and a final read must run again. Six results require five executions. The pen count falls from 12 to 7.

Here is a smaller example. Use `from tools import ...` when importing the package from its parent.

~~~python
from dispatch import Job, Operation, Ref, dispatch

rows = {"north": {"count": 7}, "south": {"count": 5}}
operations = {
    "read": Operation(lambda a: rows[a["region"]], pure=True, version="2026-01"),
    "add": Operation(lambda a: a["x"] + a["y"], pure=True),
}
jobs = [
    Job("north", "read", {"region": "north"}),
    Job("copy", "read", {"region": "north"}),
    Job("south", "read", {"region": "south"}),
    Job("total", "add", bindings={
        "x": Ref("north", ("count",)),
        "y": Ref("south", ("count",)),
    }),
]
batch = dispatch(jobs, operations, workers=4)
assert all(r.ok for r in batch.results)
assert batch.results[-1].value == 12
assert (batch.executed, batch.reused, batch.skipped) == (3, 1, 0)
~~~

## Choosing the execution policy

Register trusted functions by name. Each accepts one dictionary and returns a JSON-compatible value. The application controls the registry. A job cannot opt itself into concurrent execution or reuse.

| Policy | Scheduling | Reuse |
|---|---|---|
| `Operation(fn)` | Exclusive on the coordinator thread | Never |
| `Operation(fn, pure=True)` | Can overlap independent pure calls | Within this batch and barrier interval |
| `Operation(fn, pure=True, reuse=False)` | Can overlap independent pure calls | Never |
| `Operation(fn, pure=True, exclusive=True)` | Exclusive on the coordinator thread | Never |

Only mark an operation pure when it is safe to run concurrently and has no relevant side effects. For reuse, the same input must imply the same outcome throughout the interval, including any failures. A read of a stable snapshot can satisfy this condition. A live HTTP read may vary between requests. If each request requires fresh work or has a separate side effect, disable reuse or leave the operation exclusive as appropriate. Set timeouts and rate limits in the application. The worker count caps simultaneous functions. Requests per second depend on their durations.

- Each job ID must be unique. Use `depends_on=("id",)` for a success prerequisite. Use `bindings={"field": Ref("id", ("rows", 0))}` to copy a result field into a new argument. Bindings add their own dependencies. Forward references within a pure region are allowed. No path is evaluated as code.
- All jobs, declared references, flags, names, arguments, cost hints and cycles are checked before execution. Missing result paths are discovered when their producers finish.
- `workers=1` keeps execution on the caller thread. `prioritize=True` uses the sum of positive integer job costs on the longest remaining dependency path. With no dependencies, higher estimated costs run first. This heuristic can lose with inaccurate hints or an unfavorable mix. The default chooses ready jobs in input order.
- `scope=Scope(scope="tenant-a", namespace="stock", environment="snapshot-7")` labels one trusted context for a batch. Separate calls to `dispatch` never share state. Separate permission domains belong in separate batches. Perform authorization before dispatch.
- Keys include the operation name, version, context, order policy and resolved arguments. Full encoded bytes are compared. Booleans, integers, floats, and the signs of floating-point zero remain distinct. Dictionary order matters unless `order_insensitive=True` is explicitly set on the operation. That flag sorts object keys recursively. List order always matters. Keys include argument data and should stay in memory.
- Arguments and outcomes use exact built-in strings, null, booleans, integers, finite floats, lists and string-keyed dictionaries. Snapshots and copies isolate mutation. Shared subtrees have value semantics. Cycles and exotic object hooks are outside this interface. Bound payload sizes in the application, particularly when a large value is repeated many times.

### Failures

Batch validation raises `ValueError` before any job runs. A completed logical job has a `Result(id, value, error)`. Check `.ok` because `None` can be a successful return. An exception in a function becomes `operation_failed`, and an unsupported output becomes `invalid_result`. All consumers of the same reused execution receive the same status. No implicit retries occur.

Missing paths give `invalid_binding`. Failed prerequisites yield `dependency_failed`. Independent jobs in the same pure interval can finish. Once there has been a failure, the next barrier and all subsequent work return `aborted`. A failing barrier also blocks all later work. Earlier writes cannot be rolled back. Interrupts and process-level exceptions propagate.

### Why dispatch is safe under the contract

The coordinator alone owns the [graph](graph/README.md), ready queue, memo and result slots. It checks each job's own prerequisites before looking for a reusable result. A late duplicate therefore cannot bypass a failed dependency. A matching ready job joins a running execution or receives an isolated copy of its finished result. A barrier separates every earlier job from every later one, and the memo is cleared before the barrier runs. Induction over completed jobs gives the same ordered outcomes as a dependency-respecting serial execution under the stated purity and error policy.

For n jobs and e dependencies, planning uses expected O(n + e) time with bounded identifier lengths. Queue updates cost O(e + n log(n + 1)). Argument validation, [key encoding](identity/README.md), value copies and the actual operations are additional. Optional recursive key sorting costs O(k log k) for a dictionary with k keys. The worker pool and reuse table last for one batch. Waiting overhead depends on the worker bound.

## Measurements

Run `python3 -B bench.py --repeat 5 --workers 4 --scale 1` to reproduce the protocol. Add `--json` for every sample. Select cases with repeated `--case` options. All times below are local wall-clock medians in milliseconds on one shared machine running Python 3.15.3. Trials rotate implementation order and include thread startup and shutdown. The dispatcher measurements include job construction, registry setup, planning, copies, execution and result ordering. Every trial checks ordered values and invocation counts.

| Batch | Calls → distinct | Loop | Pool | Keyed loop | Keyed pool | Plain dispatcher | Reuse, 1 worker | Reuse, 4 workers | Reuse + priority |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Unique | 12 → 12 | 61.229 | 20.411 | 62.675 | 20.324 | 20.647 | 61.064 | 20.770 | 16.827 |
| Mixed | 16 → 9 | 79.701 | 24.516 | 47.460 | 17.998 | 25.619 | 47.161 | 17.218 | 13.149 |
| Repeated | 20 → 4 | 97.049 | 26.168 | 19.274 | 6.545 | 26.771 | 20.457 | 6.810 | 6.760 |
| Skewed | 7 → 7 | 36.409 | 14.348 | 37.045 | 14.430 | 14.469 | 37.207 | 14.862 | 10.911 |
| Hot | 80 → 4 | 392.877 | 99.075 | 19.717 | 7.800 | 100.457 | 21.132 | 7.978 | 7.455 |
| CPU ranking | 48 → 4 | 7.838 | 8.391 | 0.597 | 1.025 | 9.493 | 1.402 | 1.423 | 1.449 |
| Tiny | 64 → 64 | 0.055 | 0.555 | 0.077 | 0.596 | 1.662 | 0.851 | 1.861 | 1.892 |

The [delayed workloads](mockbench/README.md) use local sleeps of 1–8 ms and exact cost hints. The hot case repeats the repeated batch four times. Its 95% duplication produces a 52.7× gain over the direct loop and 13.3× over the direct pool. A request-specific dictionary and pool already achieve a similar time. The keyed baselines use the hashable request records directly and restore input order. They have no general dependency or state-boundary work. The plain dispatcher runs every job without reuse or cost priority.

The [CPU case](mockbench/cpu.py) ranks 1,024 rows for the closest eight entries. Reuse saves real computation. A simple keyed loop is fastest here. The tiny case removes all sleeps and duplicates. It shows the overhead of validation, copying, scheduling and threads. Use a direct loop for cheap, independent, unique work. Thread overlap is most useful for blocking operations. These local numbers make no prediction about network or remote service latency.

## Checks

`check.py` runs the dispatcher, planner, identity and fixture tests. They include every three-job graph and barrier choice, 72 seeded DAGs compared with an independent serial interpreter, in-flight coalescing, forwarding of nested results, input and result mutation, numeric identity, barrier separation and failure handling. Concurrency checks use synchronization events. There is no timing threshold for a speedup.
