# Run asynchronous jobs as their inputs become available

A Python 3.10+ standard-library scheduler for a directed acyclic graph (DAG). It limits the number of running jobs, starts a join once every input succeeds, and returns values in a predictable order even when workers finish out of order. The graph can be reused across runs.

The main gain comes from removing waits between unrelated jobs. In a four-worker pipeline with nine stages, critical-path priority finished in **158 ms** versus **457 ms** with level barriers and **166 ms** with a FIFO ready queue. These are medians with synthetic delays. For an in-memory compression workload, a specialized thread pool was faster than the generic scheduler. [The short summary](SUMMARY.md) gives the main results and limits.

## Run locally

Run these commands from this directory. No installation is needed.

~~~sh
python3 -B check.py
python3 -B bench.py --quick
python3 -B bench.py
python3 -B bench.py --case pipeline --limit 9 --repeats 5 --unit-ms 4 --json
python3 -B timeline.py --witness pipeline
python3 -B chunks.py
python3 -B selection.py --repeats 12
python3 -B memory.py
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
| `depth` | Give the newest group of ready children priority over older jobs. Start roots and siblings in declaration order. This can reduce the lifetime of large intermediate values. |
| `levels` | Finish an entire level before moving to the next. Refill free slots within a level using the same priority as `critical`. |
| `serial` | Run the plan's deterministic topological order one job at a time. |

A duration is a finite nonnegative estimate in any consistent unit. The default is one. Estimates influence priority only. [The planner](planning.py) rejects cycles, unknown prerequisites, duplicate names and duplicate edges before a worker can start. It builds reverse edges, levels, a topological order and the longest estimated path in $O(E+V\log V)$ time and $O(E+V)$ space.

[The executor](execution.py) keeps counts of unfinished prerequisites. For ready-queue policies, each success decrements the counts of its direct consumers. A transition to zero admits the consumer to the ready queue. Failure blocks every descendant, so no join can observe partial inputs. Each edge is processed a bounded number of times. Counting queue operations and dependency bookkeeping after target selection, FIFO and depth execution use $O(V+E)$ scheduling work and critical priority uses $O(E+V\log V)$. At most `limit` worker tasks are live, even when thousands of jobs are ready. Graph storage and retained values are separate from this task bound.

## Results, failures and cancellation

* The worker receives a job name and a read-only mapping of **direct** prerequisites. Shared values are passed by reference. Treat them as immutable.
* `report.order` records launch order. `states`, `values`, `errors` and `spans` iterate in declaration order. Each span is a pair of start and finish offsets in seconds. `peak` counts occupied task slots.
* By default, `report.results()` returns all selected jobs, including prerequisites, in declaration order. `report.results(names)` preserves explicit ordering and duplicates. Missing, discarded or unsuccessful values raise `KeyError`. For partial success inspect `report.states` and `report.values`.
* `targets` restricts the plan to requested jobs and their transitive prerequisites. Priorities are recomputed for that subgraph. With `keep_intermediates=False`, default recovery follows the original target sequence, or all sinks in declaration order when no targets were supplied. The scheduler drops its stored intermediate once the last consumer has taken it or become blocked. Workers, returned objects and exception tracebacks may still hold references.
* States are `succeeded`, `failed`, `blocked` and `cancelled`. A worker exception or worker cancellation blocks dependent jobs. Independent work continues. `fail_fast=True` stops admission on the first observed failure or cancellation and drains running tasks. Jobs already finished retain their outcomes.
* With explicit targets, `cancel_unused=True` removes unfinished branches that lose their last path to a requested output after a failure. A shared prerequisite stays live while any target needs it. Use this only for work that can safely be skipped.
* `timeout` is a positive per-job budget in seconds starting at worker entry. A fired timeout requests cancellation and produces a failure, including when a worker suppresses that request and returns a late value. Cancelling the outer run drains admitted tasks before propagating cancellation. The scheduler sends at most one interrupt per task across pruning, timeout and outer cancellation. A worker that cancels itself can still receive a separate scheduler interrupt.
* Cancellation is cooperative. Blocking code delays the event loop and its timers. A thread or other external operation already running can continue after its awaiting coroutine is cancelled. Workers should release their resources in `finally` and avoid untracked child tasks.

## Selecting outputs and limiting memory

`plan.for_targets(names)` checks whether the request already includes every sink. Every task in a finite DAG reaches a sink, and an omitted sink cannot be another target's prerequisite. A complete selection therefore reuses the original immutable plan after checking the names. For $t$ requested names this takes expected $O(t)$ time. Otherwise the planner traverses just the selected ancestors. It restores declaration order by sorting their stored ranks, switching to a linear scan once at least one quarter of all jobs are needed. The crossover is a heuristic. With $k$ retained jobs and $e$ retained edges, re-planning costs expected $O(t+e+k\log(k+1))$.

[The selection benchmark](selection.py) times an already built 1,921-task graph with 128 reductions sharing one input. The stronger reference walks only the ancestors, filters declarations and reuses the full plan when possible. All three implementations returned equivalent plans, including order, ranks and priorities. After a 6.499 ms one-time plan build, a 12-repetition run gave these median selection times. A nearly complete selection was slower here.

| Selected jobs | Scan (µs) | Scan with full-plan reuse (µs) | Planner (µs) |
| ---: | ---: | ---: | ---: |
| 16 | 125.3 | 122.9 | 40.8 |
| 241 | 590.8 | 587.6 | 565.3 |
| 1,906 | 5,320.0 | 5,374.4 | 5,953.7 |
| 1,921 | 5,349.2 | 625.5 | 42.8 |

[The memory demonstration](memory.py) gives each of 48 independent producers one digest job and joins the ordered digests. Each producer returns 64 KiB. With four slots, releasing intermediates alone leaves the peak high under critical priority, since ready producers outrank the short digest jobs. Depth priority runs those consumers promptly. Peak traced Python allocations during execution were approximately **0.30 MB for depth versus 3.18 MB for critical** with release enabled. Both retained zero producer bytes in the final report. On this graph depth admits at most four outstanding producer–digest pairs because every ready digest goes ahead of any new producer. This is a measurement for that graph only. It excludes the plan and untraced native allocations.

## Reproducible comparisons

[The benchmark](bench.py) uses the same [seven fixtures](fixtures.py) for the plain loop and four latency policies. Depth priority is measured separately for memory use. The direct baseline awaits jobs sequentially in a supplied topological order without constructing a plan. Each timed run includes fresh worker setup, planning where needed, dispatch, synthetic work, hashing and ordered result recovery. Every job verifies its direct inputs, prerequisites and concurrency cap. The harness compares every value and launch set against an independent evaluator after timing, and rotates method order across repetitions.

One local run on CPython 3.15.3, macOS arm64, used `python3 -B bench.py --repeats 5 --unit-ms 4 --limit 4`. All 175 trials passed. Values below are median milliseconds. Small differences can be timer noise on a shared host.

| Workload | Direct | Serial | Levels | FIFO | Critical |
| --- | ---: | ---: | ---: | ---: | ---: |
| Straggler next to a chain | 151.48 | 154.89 | 135.42 | 81.89 | 85.39 |
| Chain declared after fan-out | 259.61 | 273.35 | 133.98 | 138.79 | 94.49 |
| Chain declared first | 253.21 | 251.43 | 136.58 | 116.79 | 94.03 |
| All-to-all barriers | 97.25 | 98.33 | 31.60 | 31.49 | 31.50 |
| Misleading duration estimates | 249.42 | 252.65 | 133.90 | 117.02 | 135.21 |
| Pipeline | 488.54 | 489.80 | 456.88 | 165.83 | 158.04 |
| Zero-delay control | 1.00 | 3.92 | 2.11 | 3.97 | 2.97 |

The pipeline was **2.89× faster than level barriers**. For the chain declared last, priority reduced the FIFO time from 138.79 to 94.49 ms. On misleading estimates, FIFO won. On the zero-delay control the direct loop won. That control still yields to the event loop and computes a digest at each job.

[The independent integer model](timeline.py) removes timer noise. At four workers the pipeline takes 110 ticks with levels, 40 with FIFO and 38 with critical priority. [The scheduling proof](SCHEDULING.md) shows why 38 is optimal for this instance and gives a counterexample to universal critical-priority superiority. With nine workers, FIFO and critical priority both take 22 ticks. In a separate nine-worker wall run, the medians were 101.72 ms FIFO, 102.68 ms critical and 482.07 ms for levels. More generally, if each of $r$ unit stages releases one independent job of length $b\ge1$ before a final unit join, $r$ workers finish the ready schedule in $r+b+1$ ticks, the length of the longest path. They can overlap every released job with the next stage. Barriers take $2+rb$ ticks, as each of the $r$ long jobs occupies a separate level.

[The compression example](chunks.py) uses no synthetic waits. It selects 12 of 16 chunks, compresses 1,114,112 bytes, computes sizes and CRCs, and returns four ordered tables with one repeated group. All methods select the same data. The two direct implementations fuse compression and indexing. The general scheduler uses a separate job for each operation and releases intermediate bytes. The plan is built once and the two-thread pool is warmed before timing. Five-repetition medians with zlib 1.2.12 were 22.295 ms direct, 13.306 ms for the specialized pool, 15.517 ms with levels, 17.356 ms FIFO and 13.787 ms critical. A simple pool is a strong choice for uniform independent work.

## Verification

`check.py -v` discovers the tests. [Differential checks](test_differential.py) run all 64 forward-edge subsets on four labelled vertices in four scenarios with all five policies, varying declarations, yields, failures, selections and retention. That gives 1,280 comparisons, 640 with intermediates dropped, plus ten targeted pruning checks. [Event-controlled checks](test_execution.py) exercise joins, timeouts, simultaneous failures, cancellation during cleanup, deep graphs, concurrency bounds and ordered recovery. Separate checks cover [planning](test_planning.py), [ideal schedules](test_timeline.py), [fixtures](test_fixtures.py) and [compression](test_chunks.py).
