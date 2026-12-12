# Parallel function batches with exact reuse

Run independent operations in a bounded thread pool or as native coroutines, start dependent work as soon as its inputs are ready, and compute duplicate pure requests once. Return one result per submitted job in the original order. A state-changing operation waits for earlier work and clears the reuse table.

The [short summary](SUMMARY.md) covers the measured gains and limits. This is general-purpose Python 3.10+ code with no third-party dependency. The included examples and benchmarks run entirely in memory.

## Try it

From this directory run

~~~sh
python3 -B check.py
python3 -B -m mockbench.example
python3 -B bench.py --repeat 5 --workers 4
python3 -B bench.py --asyncio --repeat 5 --workers 4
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

## Coroutine functions

Use `await dispatch_async(...)` with an all-coroutine registry. It shares the dependency, reuse and error policy with `dispatch`. Each dispatch validates the handler type before launching work. An ordinary function that returns an awaitable needs an explicit `async def` wrapper.

~~~python
import asyncio
from dispatch import Job, Operation, dispatch_async

async def read(args):
    await asyncio.sleep(0)  # A local stand-in for nonblocking I/O.
    return {"item": args["id"]}

async def example():
    jobs = [Job(str(i), "read", {"id": i % 4}) for i in range(20)]
    result = await dispatch_async(jobs, {"read": Operation(read, pure=True)}, workers=3)
    assert (result.executed, result.reused, result.skipped) == (4, 16, 0)

asyncio.run(example())
~~~

Only ready physical calls get tasks. At most `workers` are in flight. A cancelled coordinator stops admitting work, cancels its outstanding children and awaits their cleanup. Each handler has its own task even with one worker, so a handler that catches its cancellation cannot resume a cancelled batch and launch a later write. Cancellation is cooperative. A handler that refuses to finish can delay cleanup. In the synchronous driver a sole ready operation can run inline. Python threads cannot forcibly interrupt a blocked function.

## Choosing the execution policy

Register trusted functions by name. Each accepts one dictionary and returns a JSON-compatible value, directly or when awaited. The application controls the registry. A job cannot opt itself into concurrent execution or reuse.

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
- Arguments and outcomes use exact built-in strings, null, booleans, integers, finite floats, lists and string-keyed dictionaries. Keep the submitted trees stable during validation and snapshotting. The dispatcher encodes static keys before copying arguments. Once the batch starts execution, snapshots and result copies isolate handler mutations. Shared subtrees have value semantics. Cycles and exotic object hooks are outside this interface. Bound payload sizes in the application, particularly when a large value is repeated many times.

### Failures

Batch validation raises `ValueError` before any job runs. A completed logical job has a `Result(id, value, error)`. Check `.ok` because `None` can be a successful return. An exception in a function becomes `operation_failed`, and an unsupported output becomes `invalid_result`. All consumers of the same reused execution receive the same status. No implicit retries occur.

Missing paths give `invalid_binding`. Failed prerequisites yield `dependency_failed`. Independent jobs in the same pure interval can finish. Once there has been a failure, the next barrier and all subsequent work return `aborted`. A failing barrier also blocks all later work. Earlier writes cannot be rolled back. Interrupts and process-level exceptions propagate.

### Why dispatch is safe under the contract

Static inputs are encoded during validation. All keys for a given operation share one immutable metadata header. Identical static payloads can share key bytes across the plan, while execution outcomes remain local to one interval. Jobs with bindings are keyed after resolution. The coordinator alone owns the [graph](graph/README.md), ready queue, memo and result slots. It checks each job's own prerequisites before looking for a reusable result. A late duplicate therefore cannot bypass a failed dependency. A matching ready job joins a running execution or receives an isolated copy of its finished result. A barrier separates every earlier job from every later one, and the memo is cleared before the barrier runs. Induction over completed jobs gives the same ordered outcomes as a dependency-respecting serial execution under the stated purity and error policy.

For n jobs and e dependencies, planning uses expected O(n + e) time with bounded identifier lengths. Queue updates cost O(e + n log(n + 1)). Argument validation, [key encoding](identity/README.md), value copies and the actual operations are additional. Optional recursive key sorting costs O(k log k) for a dictionary with k keys. The worker pool and reuse table last for one batch. A completion queue releases work incrementally.

## Measurements

Run `python3 -B bench.py --repeat 5 --workers 4 --scale 1` to reproduce the protocol. Add `--json` for every sample. Select cases with repeated `--case` options. All times below are local wall-clock medians in milliseconds on one shared machine running Python 3.15.3. Trials rotate implementation order and include thread startup and shutdown. The dispatcher measurements include job construction, registry setup, planning, copies, execution and result ordering. Every execution trial checks ordered values and invocation counts. The thread dispatcher includes its result ID and status checks in the timer. The coroutine version performs those checks after stopping its timer.

Use `python3 -B bench.py --setup --repeat 31 --case hot --case tiny --case cpu` to isolate input-order preparation, including validation, snapshots, exact static keys, graph building and the ready queue. The 31-trial medians were 0.603 ms for hot, 0.436 ms for tiny and 0.355 ms for CPU. This timing excludes job construction, worker startup and execution.

### Threaded batches

| Batch | Calls → distinct | Loop | Pool | Keyed loop | Keyed pool | Keyed priority | Plain dispatcher | Reuse, 1 worker | Reuse, 4 workers | Reuse + priority |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Unique | 12 → 12 | 62.668 | 20.780 | 61.164 | 20.419 | 16.614 | 20.860 | 62.059 | 20.737 | 16.932 |
| Mixed | 16 → 9 | 80.826 | 25.328 | 47.621 | 17.850 | 11.968 | 24.219 | 47.504 | 17.860 | 12.774 |
| Repeated | 20 → 4 | 97.508 | 27.206 | 19.946 | 7.735 | 7.684 | 26.908 | 20.313 | 6.699 | 7.846 |
| Skewed | 7 → 7 | 37.585 | 14.188 | 36.976 | 14.158 | 10.269 | 13.527 | 37.725 | 14.322 | 10.462 |
| Hot | 80 → 4 | 394.835 | 100.353 | 19.992 | 7.408 | 7.728 | 101.297 | 21.221 | 8.352 | 8.074 |
| CPU ranking | 48 → 4 | 6.399 | 7.006 | 0.565 | 0.722 | 0.742 | 8.242 | 0.897 | 1.056 | 1.088 |
| Tiny | 64 → 64 | 0.048 | 0.503 | 0.069 | 0.538 | 0.531 | 1.572 | 0.530 | 1.577 | 1.511 |

The [delayed workloads](mockbench/README.md) use local sleeps of 1–8 ms and exact cost hints. The hot case repeats the repeated batch four times. Its 95% duplication produced a 48.9× gain over the direct loop and 12.4× over the direct pool with priority enabled. Priority dispatch took 7.216 to 8.401 ms across the five trials. The specialized keyed pool was faster at a median 7.408 ms. In the mixed case reuse and priority took 12.774 ms, compared with 25.328 ms for the direct pool and 11.968 ms for the specialized keyed priority baseline.

The keyed baselines use the hashable request records directly and restore input order. The keyed priority baseline sorts distinct requests by descending delay estimate. CPU and tiny have no unequal cost hints, so this method runs the same algorithm as keyed pool for those two workloads. These specialized approaches can be faster when requests are already hashable, independent and safe to combine. They have no dependency or state-boundary work. The plain dispatcher runs every job without reuse or cost priority.

The [CPU case](mockbench/cpu.py) ranks 1,024 rows for the closest eight entries. Reuse saves real computation. A simple keyed loop is fastest here. The tiny case removes all sleeps and duplicates. It shows the overhead of validation, copying, scheduling and threads. Use a direct loop for cheap, independent, unique work.

### Coroutine batches

Run the same command with `--asyncio`. Timings include task creation in a running event loop. The gather baselines use a semaphore with the same concurrency cap. Keyed gather groups identical immutable requests before creating tasks. The dispatcher creates tasks incrementally and uses the exact delay hints.

| Batch | Calls → distinct | Await loop | Bounded gather | Keyed gather | Reuse + priority |
|---|---:|---:|---:|---:|---:|
| Unique | 12 → 12 | 56.643 | 16.978 | 17.001 | 14.262 |
| Mixed | 16 → 9 | 73.786 | 20.911 | 15.245 | 11.326 |
| Repeated | 20 → 4 | 98.397 | 23.535 | 6.322 | 6.869 |
| Skewed | 7 → 7 | 33.962 | 11.854 | 11.888 | 8.595 |
| Hot | 80 → 4 | 368.149 | 85.856 | 6.247 | 6.918 |
| Tiny | 64 → 64 | 0.046 | 0.273 | 0.300 | 1.534 |

On the hot case, reuse with priority was 53.2× faster than the await loop and 12.4× faster than bounded gather. Keyed gather still finished sooner. The thread and coroutine runs were timed separately under changing load. Compare methods within each table. These local numbers make no prediction about network or remote service latency.

## Checks

`check.py` runs the dispatcher, planner, identity and fixture tests. They include every three-job graph and barrier choice, 72 seeded DAGs compared with an independent serial interpreter, 12 coroutine replays from those DAGs, cancellation and child cleanup, in-flight coalescing, forwarding of nested results, input and result mutation, numeric identity, barrier separation and failure handling. Concurrency checks use synchronization events. There is no timing threshold for a speedup.
