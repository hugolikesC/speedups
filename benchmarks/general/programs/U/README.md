# Reusing a decision over an interval

Many integer requests differ while making exactly the same decisions. A line
break can survive a one-pixel resize, a queue can admit the same jobs with
slightly more time, and a route search can ignore a change on an unused link.

`trial.py` exposes `cases(seed)`, `label()`, `direct(payload)`, `strong(payload)`
and `optimized(payload)`. A payload is `(kind, data, requests)`. Data and
requests are immutable tuples. Each function returns one complete tuple of
answers in request order. Requests are nonnegative integers below 2²⁵⁶.
All indices start at zero.

| Kind | Fixed data | Answer for each request |
|---|---|---|
| `wrap` | Positive control widths in 1/64 pixel units | Exclusive end indices of greedily filled rows. An oversized control occupies its own row. |
| `jobs` | Positive durations in microseconds, in priority order | Indices admitted by taking each job that still fits the total time budget. |
| `hops` | At least one vertex, each with a row of zero or more (destination, delay) pairs with nonnegative delays | Minimum hops from vertex zero using directed links within the per-link delay limit. Unreachable vertices have distance −1. |

The first three traces interleave requests around several operating points
with jitter and occasional exact retries. The fourth spreads time budgets
across the full range of a different queue.

```python
from trial import direct, strong, optimized

job = ("jobs", (5, 8, 3), (8, 12, 13, 7))
expected = ((0, 2), (0, 2), (0, 1), (0,))
assert direct(job) == strong(job) == optimized(job) == expected
```

At budget 8, taking job 0 requires at least 5, skipping job 1 requires less
than 13 and taking job 2 requires at least 8. The same answer holds throughout
[8, 13). At 13 the second job fits, so reusing that answer would be wrong.

## Methods and boundaries

* Direct runs the greedy loops or breadth-first search for each request.
* Strong indexes the fixed data once. Wrapping uses prefix sums and binary
  searches to jump to row ends. Admission uses a prefix search and links
  to the next strictly cheaper job after a rejection. Both memoize exact
  requests. For hops, binary search among distinct delays identifies the
  entire enabled edge set, so one search suffices per visited rank.
* Optimized runs the direct solver on a miss with a comparison recorder
  in place of the integer. Every observation has the form `q < cut`.
  A true comparison lowers the exclusive upper bound. A false comparison
  raises the inclusive lower bound. Earlier outcomes determine the next
  cutoff, so induction preserves the entire trace and answer inside that
  interval. Two different traces cannot overlap. Binary search on lower
  bounds and one upper-bound check therefore suffice for reuse.

Only deterministic solvers that use the request exclusively in these
comparisons are eligible. Returning the request, doing arithmetic on it
or reading changing external state can invalidate the certificate. All
indexes are local to one call. The common policy switches the remaining
stream to the strong method after 12 consecutive misses or a miss with
64 stored intervals. It never reads later requests to choose a method.

For R stored intervals a hit costs O(log(R + 1)) lookup plus one answer
reference. A miss pays for direct evaluation, an intercepted comparison
per observed threshold and O(R) insertion. The two index arrays hold at
most 64 entries each. A fallback pays fresh setup and can cache one result
per remaining distinct request or graph rank. All methods retain the
returned answers and materialize the outer tuple. A small input, frequent
boundary crossings or cheap precompiled ranks can favor the controls.

Run `python3 -B check.py` from this directory with CPython 3.10 or later.
The checks include independent reference algorithms, small exhaustive
inputs, interval endpoints, both fallback triggers and prefix consistency.
