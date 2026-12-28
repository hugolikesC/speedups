# Reuse a calculation by learning the fields it reads

Put `@Reuse` on a pure step that takes a record. Keep the final assembly
outside that step so the output can vary even when the step repeats.
The caller supplies no key, branch rules or estimate of future reuse.

```python
from experiment import Reuse

@Reuse
def selected(row):
    return row[2 + row[1]]

rows = ((10, 0, 4, 7), (11, 0, 4, 9), (12, 1, 4, 9))
assert [(r[0], selected(r)) for r in rows] == [(10, 4), (11, 4), (12, 9)]
```

The first two calls share a result. The third reads a different column.

## Contract and correctness

Use one instance per fixed, deterministic function. Rows are equal-width
tuples of bounded built-in integers. The function's only observation of
a row is through valid built-in integer subscripts. It may choose the next
index from earlier values. Other inputs, such as rate tables, stay fixed.
Return a bounded, immutable value made of integers, None or tuples of those.
Use value semantics, sequential calls and no side effects, exceptions,
reentry, row escape or identity observations. Rebuild on configuration
changes. For example, reading a mutable exchange rate outside the row
would permit a stale hit. A narrower row could invalidate a speculative
index even when the current computation would skip it.

On a miss, a proxy forwards reads and remembers their indices in order,
including repeats. Each observed index sequence gets an `itemgetter`
and its own dictionary mapping the extracted values to the result.
The empty sequence uses a constant key. A hit runs no callback. Equality
of the first observation forces the same next read or return. Induction
on the recorded reads forces the same control flow and result, even if
unread fields change. Dictionary equality resolves hash collisions.
A miss always runs the original calculation once. Final assembly visits
each row in input order.

## Limits and costs

Try at most two sequences, oldest first. They share 64 results. A third
sequence replaces the oldest table. At capacity, evict the oldest result
from the largest table, breaking ties in favor of evicting from the older
table. A single path can use all 64 slots. Probing reads up to eight fields
per sequence and hashes the resulting key. Paths over eight reads are
rejected after execution. Tracking stores at most nine indices, though
every remaining read still passes through the proxy. After 32 consecutive
misses, execute the next 96 calls directly and then resume probing.

With P sequences, K total results and D recorded indices, retained data
is O(PD + K(D + R)) words for results of at most R words. No input row
is retained by the wrapper between calls. Setup creates one empty mapping.
Expected lookup cost is O(PD) for bounded integers and ordinary hashes.
A traced miss adds forwarding for every read, O(D) key construction and
insertion, up to P size checks on eviction, and possibly a table release
costing O(K(D + R)). Each entry is released at most once. Hash collisions
can require O((P + K)D) comparisons. The demonstration's optional counters
are outside the cache.

## Deterministic comparison

Run `python3 -B experiment.py` and `python3 -B check.py` under Python 3.10+.
Every method produces the full ordered tuple of (ID, result) pairs.
The experiment checks both instrumented and plain wrappers against direct
execution. The three keyed baselines use one 64-entry FIFO each, keyed
by the whole row, all fields after ID, or a hand-coded sufficient key.

| 512 rows per case | Direct calls | Whole | Drop ID | Hand key | Learned | Direct → learned inner visits |
|---|---:|---:|---:|---:|---:|---:|
| Cheapest shipping quote | 512 | 512 | 16 | 16 | 16 | 32,768 → 1,024 rates |
| Greedy line wrapping | 512 | 512 | 12 | 12 | 12 | 24,576 → 576 words |
| Longest streak above threshold | 512 | 512 | 512 | 16 | 16 | 49,152 → 1,536 samples |
| Mixed quote weights | 512 | 512 | 135 | 135 | 135 | 32,768 → 8,640 rates |
| Unique quote weights | 512 | 512 | 512 | 512 | 512 | 32,768 → 32,768 rates |
| Addition | 512 | 512 | 16 | 16 | 16 | No inner loop |
| Three alternating paths | 512 | 512 | 3 | 3 | 512 | No inner loop |
| Nine forwarded reads | 512 | 512 | 1 | 1 | 512 | 4,608 → 4,608 terms |
| Replayed identical orders | 512 | 16 | 16 | 16 | 16 | 32,768 → 1,024 rates |

Inputs and immutable tables are prepared once for all methods. Each
execution visits exactly 64 offers, 48 word widths or 96 samples in
the three applications. In the streak case the selector chooses one
of two channels. Varying the inactive channel creates 128 combinations
after dropping the ID, but only 16 selected keys. In the other two
applications dropping the ID already suffices.

Each keyed baseline builds and probes 512 keys, inserts once per callback
and evicts once per insertion beyond 64. The experiment also prints
learned probes, fields read for probes, forwarded reads, stores, fields
read again for stores, projection builds, whole-table drops, evicted
entries, rejected wide traces and bypasses. Each store includes one path
lookup. Stores plus wide rejections count proxy allocations.

For quotes, 496 saved evaluations must cover 512 wrapper dispatches,
511 probes reading 1,022 fields, 16 traces forwarding 32 reads, 16
stores reading another 32 fields and one projection build. The streak
case needs 773 probes reading 1,546 fields with two builds. Reuse pays
only when avoided work costs more than all these extra operations.
Counts do not establish elapsed speed. A known cheap key can avoid
discovery. Addition alone gives little reason to pay for a lookup.

Replacing every fifth weight with a fresh one costs 135 evaluations and
71 evictions. Unique weights trigger 128 stores, 64 evictions and 384
bypasses without saving a call. Three cyclic paths evict one another
126 times. The pause
can skip a new hot phase, and occasional hits can defeat it even on a
mostly cold stream. The stress checks exercise both failures. Keep direct
execution for cheap, unstable or largely unique steps.

## Related ideas

This combines familiar memoization, dynamic dependency tracking and
specialization of observed accesses. Selective memoization and
self-adjusting computation also exploit partial dependencies. This
prototype keeps a few flat projections and recomputes the whole step
on a miss. It maintains no dependency graph. No novelty claim is made.
