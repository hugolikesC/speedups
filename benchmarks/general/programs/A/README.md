# Reusing the last answer with one local repair

A batch of edits can contain many writes that provably preserve a result and
one that matters. The previous result is then still a valid starting point
for repairing that one exception. This can avoid both a full recomputation
and the cost of building an index for a short job.

## Run

Use Python 3.10+ and the standard library. Run `python3 -B check.py` from
this folder, or pass the path to the script from another working directory.
`trial.py` contains the entire implementation. `cases(seed)` supplies four
jobs in the order described by `label()`. Each of `direct`, `strong` and
`optimized` takes one job and returns the initial answer followed by one
answer per batch, in order.

```python
from trial import direct, optimized, strong

heights = (0,) * 8 + (100,) + (0,) * 8
job = ("profile", None, heights, (((8, -20), (5, 30)),))
answer = optimized(job)
assert answer == direct(job) == strong(job)
assert answer[0] == ((0, 0), (8, 100), (16, 0))
assert answer[1] == ((0, 0), (5, 30), (16, 0))
```

The new height at 5 lies below the old envelope. Lowering the peak at 8
exposes it. A correct repair must use the updated heights, including the
one that passed the initial check.

## Common rule

A job is `(operation, configuration, initial_rows, batches)`. Initial rows
are immutable. Each batch is an ordered tuple of `(index, replacement)`
pairs for a fixed-length list. Indices are zero-based. Only the final state
of a batch is observable. Every call starts from scratch.

For a sparse batch, keep the last write to each slot. A predicate may accept
a write only if it preserves the entire previous answer for **every** valid
list with that answer and that old row at that slot. Distinct slot writes
commute. Conceptually perform all accepted writes first. Induction shows
that the old answer is still exact. With zero rejected writes, reuse it.
With one, apply the application's single-edit repair to the updated rows.

A batch with more than one write per eight slots, or two rejected writes,
triggers a full solve. On a second consecutive such batch, build the
indexed control at that revision and feed it the remaining stream in order.
These thresholds are heuristics. Each batch is consumed before the next
is requested. The implementation retains no results between jobs.

## Applications and controls

* **Terrain.** `profile` takes `None` and a tuple of integer heights at successive
  horizontal coordinates. Return the ordered vertices of the upper convex
  hull, dropping collinear interiors. The direct monotone stack is linear.
  The indexed control rebuilds edited 16-point blocks and joins their upper
  hulls when a block hull changes. The predicate uses integer comparisons
  with the segment above a sample. Raising a point cannot expose any other
  hidden sample, so the old vertices plus the raised point suffice. Lowering
  a vertex preserves all other strict vertices. Only the span between its
  neighboring vertices needs another scan, clipped at the endpoints.
* **Dependencies.** `schedule` takes a vertex count and rows of
  `(destination, source, nonnegative_delay)` in nondecreasing destination
  order. Each source precedes its destination. The destination of each slot
  is fixed. Return all earliest start times, starting from zero and taking
  the largest incoming constraint at each task. A slack edge may change
  without exceeding its previous destination time. This preserves every
  existing maximum. The direct solve visits all edges. The indexed control
  uses binary search to revisit affected tasks in order and rebuilds the
  suffix after the first changed time. A single repair uses this same
  procedure at just the exceptional destination.
* **Documents.** `search` takes `(term, limit)` and byte lines. Return
  `(line_index, first_byte_offset)` pairs for the first `limit` matching
  lines. The term is bytes and the limit is nonnegative. Direct search
  stops at the limit. The indexed control maintains offsets and sorted hit
  indices. Changes beyond a full prefix, or preserving the first offset,
  need no repair. One exception can insert, reposition or remove a hit.
  Removing a hit from a full result can require finding one more match
  beyond the old cutoff. The adverse job repeatedly changes two early hits.

## Costs and limits

All setup, edits and answer construction occur inside each call. For `n`
rows and `k` writes, the common method starts with an `O(n)` list copy and a
direct solve. Sparse batches cost expected `O(k)` bookkeeping and temporary
space plus the predicates. A terrain test costs logarithmic time in hull
size, a schedule test takes constant arithmetic, and a text test can scan
both versions of the line. Repairs can still span the full input. A changed
answer costs space for its immutable tuple. Repeated answers share one tuple.
The indexed controls retain block hulls, task rows or line offsets and hit
indices. Switching after misses can pay for both strategies.

`check.py` compares all outputs with independent references, checks the
predicates and repairs separately, and covers ties, newly exposed inputs,
repeated indices, empty batches, dense edits and saved answers. The method
requires a sound application predicate and repair. Arbitrary opaque programs
do not supply them automatically.
