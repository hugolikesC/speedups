# Do the work once, deliver every result

Several panels on an inventory screen need the same product count. Reads can share a result until a reservation changes the count. Then the next read must run again. The scheduler handles both cases, overlaps independent jobs and returns one result per job in submission order.

## Where the time went

The largest gain came from 80 local requests for four distinct values. Each simulated operation waited 2, 3, 5 or 6 ms. Four invocations supplied all 80 results. This workload deliberately has 95% duplication.

The table gives median wall times in milliseconds over five trials on Python 3.15.3.

| Method | Calls | Coroutines | Threads |
|---|---:|---:|---:|
| Direct serial loop | 80 | 368.149 | 394.835 |
| Direct parallel execution | 80 | 85.856 | 100.353 |
| Group by request, then run in parallel | 4 | 6.247 | 7.408 |
| General dispatcher with reuse and priority | 4 | 6.918 | 8.074 |

The coroutine dispatcher was **53.2× faster than the serial loop and 12.4× faster than bounded gather**. The threaded dispatcher achieved 48.9× against its own loop and 12.4× against its pool. The specialized dictionary approach was faster than either dispatcher. It is a good choice for independent, hashable requests with no state changes.

These are measured elapsed times with **simulated waits**. No network service was contacted. Both parallel baselines and the dispatcher allowed four simultaneous operations. The dispatcher had exact delay estimates and started longer jobs first. The two runs took place under different system loads.

For a real CPU task, 48 queries selected the closest eight rows from a 1,024-row catalog by weighted distance. Four distinct queries remained. The direct loop took 6.399 ms, single-worker dispatch with reuse took 0.897 ms and a simple dictionary loop took 0.565 ms. Reuse saved computation even with one worker.

## What makes sharing safe

The caller registers each function. Only explicitly pure functions can overlap. The key includes function name, version, execution scope, namespace, environment, order policy and resolved arguments. A shared immutable header holds the fixed fields. The dispatcher compares full bytes, distinguishing booleans, integers, floats and signed zero. Dictionary order matters by default.

A job can use a field from another result. Only after its own prerequisites succeed can it join a running call or reuse a finished one. An unmarked or exclusive operation waits for earlier jobs, runs alone and clears the reuse table. The next read cannot inherit a stale value across the write. A failed prerequisite blocks its dependants, and an error prevents subsequent writes.

Only share work when equal inputs guarantee equal outcomes, including errors. The scheduler cannot prevent unrelated code from changing external state. Use exclusive access for changing data unless a stable snapshot is available. Use separate batches for distinct permission domains.

## Cost and limits

Preparing the 80-job threaded batch took a median of 0.603 ms over 31 trials. This includes validation, snapshots, exact keys, graph construction and the ready queue. It excludes job creation, worker startup and execution. End-to-end dispatcher times include those costs. For 64 distinct requests with no simulated delay, the direct loop took 0.048 ms and threaded dispatch with reuse took 1.577 ms. A direct loop won for these small unique operations. Cost hints can help with uneven waits, but inaccurate estimates or extra scheduling work can erase the gain.

## Reproduce

Use Python 3.10 or newer with the standard library. From this directory run

~~~sh
python3 -B check.py
python3 -B bench.py --repeat 5 --workers 4 --scale 1
python3 -B bench.py --asyncio --repeat 5 --workers 4 --scale 1
python3 -B bench.py --setup --repeat 31 --case hot --case tiny --case cpu
~~~

Add `--json` to a benchmark command for all raw timings. Each execution trial verifies ordered outputs and invocation counts. See [README.md](README.md) for worked examples and all workloads.
