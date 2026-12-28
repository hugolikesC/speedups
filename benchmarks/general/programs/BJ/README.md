# Ordered range queries with two cached halves

This benchmark takes a static batch of intervals over one immutable source.
The applications need associative, order-preserving summaries. They can
share the index even when their operations have no inverse.

## Interface and examples

`cases(seed)` supplies four jobs and `label()` describes them in order.
Each job is `(operation, data, requests)`. Both sequences are tuples. Each
request is `(lo, hi, context)` with **inclusive** zero-based endpoints,
0 ≤ lo ≤ hi < len(data). The three functions `direct`, `strong` and
`optimized` return a tuple of all answers in request order, including
duplicates. An empty batch returns `()`. No cache survives a call.

| Operation | Source items and context | One answer |
|---|---|---|
| `schedule` | Jobs (release time, positive duration, due date) and a starting time | Final completion time and maximum signed lateness |
| `peak` | Signed sensor excesses and context `None` | Largest sum of a contiguous subrange, allowing an empty sum of zero |
| `stencil` | Pairs of 64-bit keep and toggle masks and an initial 64-bit row | Final row after each update `(row & keep) ^ toggle` |

Use integer values within the benchmark bounds. For scheduling, each job
starts when both the machine and the job are ready. With the first two
jobs below, the machine waits until 10, finishes at 11 then 13 and misses
the second due date by 11. Starting later changes both answers.

```python
from trial import optimized

jobs = ((10, 1, 11), (0, 2, 2))
requests = ((0, 1, 0), (0, 1, 20), (0, 1, 0))
assert optimized(("schedule", jobs, requests)) == ((13, 11), (23, 21), (13, 11))
```

## What is cached

An interval of jobs represents two functions of the incoming time t.
Completion is max(t + d, f) and worst lateness is max(t + u, v).
Substitution gives the four-integer summary of consecutive intervals.
A sensor summary stores total, best prefix, best suffix and best internal
sum. A peak spanning a cut uses the left suffix plus the right prefix.
Stencil summaries compose the two masks in execution order. These summaries
handle a new context without keying a cache by each possible starting value.

The direct method scans every requested slice, including the cost of the
temporary tuple slices. The strong control builds an iterative segment
tree. It gathers left blocks in forward order and prepends right blocks.
Both indexed methods evaluate the last one or two summaries directly.

The optimized method builds a **disjoint sparse table**. For each aligned
block of length 2h it stores every suffix of the left half and every prefix
of the right half. The highest differing bit of lo and hi selects the one
level where they occupy opposite halves of the same block. The two stored
ranges meet exactly once at the cut, with no gaps or repeated elements.
Equal endpoints use a single leaf. Higher levels handle incomplete final
blocks only when they have a right half.

## Costs and limits

With n items, q requests and L total requested items, direct work is O(L).
The tree uses O(n) setup and space and O(log n) work per request. The
disjoint table uses O(n log n) setup and space and O(1) per request.
All methods also materialize q answers. These bounds assume fixed-size
values. The indexed implementations scan for a range longer than eight,
stopping at the first such range. They fall back to direct for fewer than
eight requests or an entirely short batch. The optimized method instead
delegates selection to the tree control if q < n or n × bit_length(n)
exceeds 65,536, limiting table allocation.

The fourth job has only short stencil ranges. It exposes the cost of
checking for indexable work even when indexing is skipped. A single long
outlier in a mostly short batch can still trigger expensive preparation.
Changing source items would require rebuilding or a different index.
Segment trees and disjoint sparse tables are established range-query methods.

Run `python3 -B check.py` from this directory with Python 3.10 or later.
The checks cover seeds 1 and 2, independent interval oracles, repeated
and reordered operations, power-of-two boundaries and the storage fallback.
