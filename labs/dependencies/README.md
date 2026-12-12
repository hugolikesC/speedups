# Run asynchronous jobs as their inputs become available

A Python 3.10+ standard-library scheduler for a directed acyclic graph (DAG). It limits the number of running jobs, starts a join once every input succeeds, and returns values in a predictable order even when workers finish out of order. The graph can be reused across runs.

The main gain comes from removing waits between unrelated jobs. In a four-worker pipeline with nine stages, the ready queue finished in **160 ms** versus **459 ms** with level barriers and **169 ms** with a FIFO ready queue. Those are medians with synthetic delays. For an in-memory compression workload, a specialized thread pool was faster than the generic scheduler. Both comparisons and the overhead controls are below.

## Run locally

From this directory, with no installation:

~~~sh
python3 -B check.py
python3 -B bench.py --quick
python3 -B bench.py
python3 -B timeline.py --witness pipeline
python3 -B chunks.py
~~~

Use `bench.py --json` for each sample, including setup and execution time. The quick run is a smoke test. Timing wins are never required for the correctness checks to pass.

## A small fan-out and join

Run this example in the same directory. From its parent directory the equivalent import is `from dependencies import Node, build_plan, run`.

~~~python
import asyncio
import zlib
from planning import Node, build_plan
from execution import run

blocks = {"left": zlib.compress(b"abc"), "right": zlib.compress(b"de")}
plan = build_plan([
    Node("joined", ("left", "right")),
    Node("length", ("left", "right")),
    Node("left", duration=3),
    Node("right", duration=2),
])

async def worker(name, inputs):
    if name in blocks:
        return await asyncio.to_thread(zlib.decompress, blocks[name])
    if name == "length":
        return sum(map(len, inputs.values()))
    return b"".join(inputs.values())

async def main():
    report = await run(
        plan, worker, limit=2, targets=("length", "joined", "length"),
        keep_intermediates=False,
    )
    if not report.ok:
        raise RuntimeError(report.errors)
    assert report.results() == (5, b"abcde", 5)
    assert report.peak <= 2

asyncio.run(main())
~~~

The two roots run once each. Both joins receive their inputs in declared dependency order. Repeated output requests reuse the computed result.

## Choosing a policy

| `policy` | Admission rule |
| --- | --- |
| `critical` (default) | Among ready jobs, start the one with the longest estimated remaining path, including its own duration. Break ties in declaration order. |
| `fifo` | Start jobs in readiness order. The initial ready queue follows declaration order. |
| `levels` | Finish an entire level before moving to the next. Refill free slots within a level using the same priority as `critical`. |
| `serial` | Run the plan's deterministic topological order one job at a time. |

A duration is a finite nonnegative estimate in any consistent unit. The default is one. Estimates influence priority only. [The planner](planning.py) rejects cycles, unknown prerequisites, duplicate names and duplicate edges before a worker can start. It builds reverse edges, levels, a topological order and the longest estimated path in $O(E+V\log V)$ time and $O(E+V)$ space.

[The executor](execution.py) keeps counts of unfinished prerequisites. Each success decrements the counts of its direct consumers. A transition to zero admits the consumer to the ready queue. Failure blocks every descendant, so no join can observe partial inputs. Each edge is processed a bounded number of times. Given a plan, successful FIFO execution uses $O(V+E)$ scheduling work and critical priority uses $O(E+V\log V)$. At most `limit` worker tasks are live, even when thousands of jobs are ready. Graph storage and retained values are separate from this task bound.

## Results, failures and cancellation

* The worker receives a job name and a read-only mapping of **direct** prerequisites. Shared values are passed by reference. Treat them as immutable.
* `report.order` records launch order. `states`, `values`, `errors` and `spans` iterate in declaration order. Each span is a pair of start and finish offsets in seconds. `peak` counts occupied task slots.
* By default, `report.results()` returns all selected jobs, including prerequisites, in declaration order. `report.results(names)` preserves explicit ordering and duplicates. Missing, discarded or unsuccessful values raise `KeyError`. For partial success inspect `report.states` and `report.values`.
* `targets` restricts the plan to requested jobs and their transitive prerequisites. Priorities are recomputed for that subgraph. With `keep_intermediates=False`, default recovery follows the original target sequence, or all sinks in declaration order when no targets were supplied. The scheduler drops its reference to an intermediate once the last consumer has taken it or become blocked. Workers, returned objects and exception tracebacks may still hold references.
* States are `succeeded`, `failed`, `blocked` and `cancelled`. A worker exception or worker cancellation blocks dependent jobs. Independent work continues. `fail_fast=True` stops admission on the first observed failure or cancellation and drains running tasks. Jobs already finished retain their outcomes.
* With explicit targets, `cancel_unused=True` removes unfinished branches that lose their last path to a requested output after a failure. A shared prerequisite stays live while any target needs it. Use this only for work that can safely be skipped.
* `timeout` is a positive per-job budget in seconds starting at worker entry. A fired timeout requests cancellation and produces a failure, including when a worker suppresses that request and returns a late value. Cancelling the outer run drains admitted tasks before propagating cancellation. Pruning, timeout and outer cancellation share a single interrupt per task to avoid interrupting asynchronous cleanup twice.
* Cancellation is cooperative. Blocking code delays the event loop and its timers. A thread or other external operation already running can continue after its awaiting coroutine is cancelled. Workers should release their resources in `finally` and avoid untracked child tasks.

## Reproducible comparisons

[The benchmark](bench.py) uses the same [seven fixtures](fixtures.py) for all five methods. The direct baseline awaits a plain loop in a supplied topological order without constructing a plan. Each timed run includes fresh worker setup, planning where needed, dispatch, synthetic work, hashing and ordered result recovery. Every job verifies its direct inputs, prerequisites and concurrency cap. The harness compares every value and launch set against an independent evaluator after timing, and rotates method order across repetitions.

One local run on CPython 3.15.3, macOS arm64, used `python3 -B bench.py --repeats 5 --unit-ms 4 --limit 4`. All 175 trials passed. Values below are median milliseconds. Small differences can be timer noise on a shared host.

| Workload | Direct | Serial | Levels | FIFO | Critical |
| --- | ---: | ---: | ---: | ---: | ---: |
| Straggler next to a chain | 156.76 | 155.83 | 138.24 | 82.56 | 82.90 |
| Chain declared after fan-out | 265.96 | 266.43 | 137.22 | 142.94 | 98.95 |
| Chain declared first | 267.69 | 269.64 | 137.30 | 122.46 | 97.67 |
| All-to-all barriers | 104.60 | 106.30 | 34.50 | 33.44 | 33.88 |
| Misleading duration estimates | 267.19 | 265.28 | 143.08 | 123.67 | 140.54 |
| Pipeline | 499.21 | 502.93 | 459.10 | 169.40 | 160.18 |
| Zero-delay control | 0.47 | 1.51 | 1.04 | 1.02 | 1.04 |

The pipeline was **2.87× faster than level barriers**. The split between FIFO and critical on the chain declared last shows the extra effect of priority. On misleading estimates, FIFO won. On the zero-delay control the direct loop won. That control still yields to the event loop and computes a digest at each job.

[The independent integer model](timeline.py) removes timer noise. At four workers the pipeline takes 110 ticks with levels, 40 with FIFO and 38 with critical priority. [The scheduling proof](SCHEDULING.md) shows why 38 is optimal for this instance and gives a counterexample to universal critical-priority superiority. With nine workers, both ready queues take 22 ticks. More generally, if each of $r$ unit stages releases one independent job of length $b\ge1$ before a final unit join, $r$ workers finish the ready schedule in $r+b+1$ ticks, the length of the longest path. They can overlap every released job with the next stage. Barriers take $2+rb$ ticks, as each of the $r$ long jobs occupies a separate level.

[The compression example](chunks.py) uses no synthetic waits. It selects 12 of 16 chunks, compresses 1,114,112 bytes, computes sizes and CRCs, and returns four ordered tables with one repeated group. All methods select the same data. The two direct implementations fuse compression and indexing. The general scheduler uses a separate job for each operation and releases intermediate bytes. The plan is built once and the two-thread pool is warmed before timing. Five-repetition medians with zlib 1.2.12 were 17.26 ms direct, 9.60 ms for the specialized pool, 12.66 ms with levels, 11.50 ms FIFO and 10.28 ms critical. A simple pool is a strong choice for uniform independent work.

## Verification

`check.py -v` discovers the tests. [Differential checks](test_differential.py) run all 64 forward-edge subsets on four labelled vertices in four scenarios with all four policies, varying declarations, yields, failures, selections and retention. [Event-controlled checks](test_execution.py) exercise joins, timeouts, simultaneous failures, cancellation during cleanup, deep graphs, concurrency bounds and ordered recovery. Separate checks cover [planning](test_planning.py), [ideal schedules](test_timeline.py), [fixtures](test_fixtures.py) and [compression](test_chunks.py).
