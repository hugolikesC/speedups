# Dependency planner

This Python 3.10+ module validates job metadata and orders ready work. It uses only the standard library. A coordinator can assign work to local workers or use the same order for concurrent requests. The planner itself performs no I/O.

## Example

Run this from the parent directory.

~~~python
from graph import plan

jobs = [
    {"id": "parse", "pure": True},
    {"id": "thumbnail", "pure": True},
    {"id": "index", "pure": True, "depends_on": ["parse"]},
    {"id": "publish"},
    {"id": "verify", "pure": True},
]
p = plan(jobs)
q = p.frontier(costs=(2, 5, 4, 1, 1))
assert q.take(2) == (0, 1)
q.finish(0)
assert q.take(1) == (2,)
q.finish(2)
assert q.take(1) == ()
q.finish(1)
assert q.take(1) == (3,)
q.finish(3)
assert q.take(1) == (4,)
q.finish(4)
assert q.done
~~~

Store results at the original indices. Here indexing can begin while thumbnail generation is still running. Publication waits for all three preceding jobs, and verification waits for publication.

## Validation and ordering

Pass a list or tuple of mappings to `plan`. IDs are unique nonblank strings, compared exactly. The optional `depends_on` is a list or tuple of distinct IDs. A job may refer to a later job within the same pure region. Both flags `pure` and `exclusive` must be booleans if given, and each defaults to false. Every job with `exclusive=True` or `pure=False` creates a global barrier. Callers are responsible for the correctness of purity declarations. Other fields are opaque.

The call raises `PlanError` on invalid scheduling data, including unknown IDs and cycles. This includes cycles formed by combining explicit dependencies with order barriers. Validate the whole batch and optional costs before starting any job.

- `ids`, `parents`, `children`, `explicit`, `epochs` and `exclusive` use original submission indices. `topological` is an execution-compatible permutation of those indices.
- `parents` contains the combined graph. Use `explicit` for propagation of dependency failures. An implicit ordering edge requires the predecessor to finish regardless of its outcome.
- `epochs[i]` counts preceding barriers. A job that changes shared state separates the pure regions before and after it.
- `ready(completed, running=())` scans the graph to inspect one valid scheduling state. For repeated updates use `frontier()`.
- Each frontier has one owner. Call `take(limit)` for available worker slots, then `finish(i)` exactly once for each returned index when its outcome is final. A skipped or failed job also needs finalization. `running` and `available` are counts. `done` is true after all jobs finish.
- `frontier(costs)` accepts a tuple of positive Python integers with one estimate per job. It orders ready jobs by the estimated cost of their longest path to a sink, including their own cost. Ties and the default unweighted frontier prefer lower indices. This is a scheduling heuristic. Wall time depends on the workload and estimates.

## Why barriers stay small

Every pure job has an incoming edge from the nearest earlier barrier if present. Each barrier waits for the pure jobs since the preceding barrier, or for that preceding barrier directly if there were no intervening jobs. Induction on barriers shows that every earlier job precedes each barrier and every later job follows it. The added edges imply no ordering among pure jobs in the same region.

For n jobs and e requested dependencies, this adds at most 2n edges. Building the graph and checking it by iterative topological sorting take O(n + e) expected time and space under ordinary hash-table assumptions and bounded ID lengths. Reverse topological order computes each path score as its job cost plus the maximum successor score, using zero for the empty maximum. The ready queue processes every edge once and each job enters and leaves the heap once. Scheduling all completions and admissions costs O(e + n log(n + 1)) time, excluding redundant polls.

## Checks

Run `python3 -B -m unittest graph.test_graph` from the parent directory. A dense specification enumerates all 512 directed dependency and barrier choices on three jobs. Every valid serial order is compared against snapshot, indexed and weighted readiness. Longest-path scores are checked by enumerating all simple paths. Tests also cover malformed inputs, forward references, duplicate completion, ties and 1,500 consecutive barriers.

The two-worker simulation gives two independent jobs of duration 3 followed in input order by a three-job chain with duration 2 per job. Input priority finishes in 9 time units. Longest-path priority finishes in 6, attaining the lower bounds from total work and chain duration. These are deterministic simulated times for that example.
