# When should a planner remove unused branches?

Run `python3 -B challenge.py` from this directory with Python 3.10+ and the standard library. The first experiment builds complete plans for subsets of jobs. The second measures actual execution on a smaller graph.

## Reuse the original order

Suppose a build needs almost every archive. Walking backwards from the requested outputs visits nearly every job. Instead, `trim` begins with the omitted final jobs. It scans the validated order backwards, revisiting a job's outgoing edges only when it may have lost a consumer or its priority may have changed.

* A job stays if it was requested or has a surviving consumer. All its consumers have already been considered. Deletion or a changed score flags its immediate inputs for review.
* Every retained job keeps every prerequisite, so its original depth survives. Deleting other jobs from the original topological order also preserves declaration-order ties. A removed job cannot unlock a retained one. At each retained launch the same earliest eligible retained job wins.
* An equal score may hide a different winning child. The algorithm rebuilds the critical path using the surviving links. It propagates zero ties to preserve signed zero.

The `project` reference shares the same shortcuts for topology, immutable data and single-child edges. It revisits every job and computes all surviving scores. Both prototypes depend on this lab's frozen Plan layout and require a validated parent. Both take linear space and at most linear work in graph size plus request length with ordinary dictionary lookups. Neither caches requests. For a complete selection both return the parent immediately after validation.

## Selection timings

Each graph has 1,061 jobs and 288 final outputs. The build graph has 96 packages, three platforms, shared tools and one test per package. The second graph has 287 independent checks plus one 774-job chain. Skipping or including that chain reverses the result suggested by output count alone.

Warm batch medians in milliseconds on CPython 3.15.0, macOS arm64, for eight selections per method over five shuffled rounds. The jobs column gives the median count retained. The scan walks ancestors and filters declarations, reusing a complete plan.

| Graph | Outputs | Jobs | Scan | for_targets | project | trim |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Build | 280 | 1,037 | 13.536 | 14.257 | 3.480 | 2.170 |
| Build | 144 | 603 | 7.590 | 7.119 | 3.284 | 3.134 |
| Build | 4 | 24 | 0.485 | 0.320 | 2.239 | 2.880 |
| Build | 288 | 1,061 | 1.127 | 0.274 | 0.349 | 0.360 |
| Skip chain | 280 | 280 | 2.172 | 2.054 | 2.529 | 2.929 |
| Include chain | 4 | 777 | 9.496 | 9.201 | 3.854 | 3.093 |

For 280 build outputs, trimming was **1.60× faster** than the optimized projection. Median setup was 1.494 ms for trimming and 1.324 ms for projection. Including one fresh parent build and eight selections gave 3.883 and 4.820 ms respectively, a **1.24×** gain. Separate medians need not add up. Timing excludes input generation and verification. A small build selection favored `for_targets` by **9×**. Close results can move with load. Choose by the expected number of retained jobs when that is known. Counting requested outputs alone can pick the slower method.

The script checks every measured plan, mapping order and full-plan reuse. It also checks 200 requests on 50 shuffled graphs against a separate backwards demand calculation followed by fresh construction.

## When direct execution wins

For two packages, 27 jobs and four slots, a synchronous digest loop took 0.068 ms. The direct async loop took 0.491 ms and critical priority took 0.727 ms with zero delay. Both async versions still check inputs and yield at every job. The synchronous loop assumes valid inputs in a supplied order.

At 1 ms of synthetic waiting per duration unit, the direct async loop took 60.865 ms, barriers 20.927 ms, FIFO 16.328 ms and critical priority 16.310 ms. These are five-round median wall times including required setup and ordered retrieval. The ready queue helps when waits can overlap. For short, already ordered local operations, a direct loop avoids scheduling overhead.
