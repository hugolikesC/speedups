# Can the previous answer certify a batch of reassignments?

**Verdict — a niche optimization.** A proof that each individual write
preserves the answer fails on even a two-item swap. Three rotations of 32
labels forced the original guard to scan 16,384 rows across four calls,
exactly as many as direct rebuilding. All four replies were identical.
Keeping live counts took one 4,096-row scan, 96 old-slot reads and 96 moves.
The useful improvement is to detect cancellation across the entire batch.

## Task and controls

A catalog has `N` fixed slots. A slot holds an immutable pair of category
and revision. Categories are integers from zero through `B - 1`. Return the
exact tuple of all `B` counts in category order, including zeros. The first
answer and all subsequent answers remain usable. Each batch supplies its
length and ordered replacements to known slots. Always apply the writes,
including repeated indices. Only the answer after the batch is requested.
Metadata changes are real writes even when the category stays the same.

Run `python3 -B independent.py` with Python 3.10+ and the standard library.
The independent reference uses `Counter` after every batch. The experiment
compares entire reply histories after mutable count storage is discarded,
as well as the final slots. It also checks 2,187 short scripts covering
every pair of assignments on three active slots and three labels, followed
by an empty batch and a further write.

* **direct** rebuilds a dense count array and freezes a tuple on every call.
* **guard** checks the previous method. If a batch has at most one write per
  eight slots, compare old and new categories until the first change. Reuse
  the answer only if every test passes. Otherwise rebuild once. Any change
  in category really does alter two counts for that individual write.
* **live** keeps the initial mutable counts. For a move from `a` to `b`,
  decrement one bin and increment the other. Freeze once if any move occurred.
* **replay** walks the batch backward after those updates. Any bin with a
  final surplus must have been a destination. Compare just the destinations
  to the previous answer, stopping at the first surplus. **log** instead
  records only actual move destinations for that backward check. Both skip
  the check when there are no moves. For batches at least as long as the
  number of bins, both compare bins directly and allocate no destination log.

## A one-pass improvement

**surplus** uses the fact that every move conserves the total count. Let
`c` be the live vector and `s` the previous immutable answer. Define `D` as
the sum of `max(c[j] - s[j], 0)` over the bins. Initially `c` and `s` agree
by construction, so set `D = 0` without scanning any bin. Before updating
distinct bins `a` and `b`, apply

```python
D += int(c[b] >= s[b]) - int(c[a] > s[a])
```

The incoming unit increases positive excess exactly when its destination
was already at or above the baseline. The outgoing unit reduces excess
exactly when its source was above baseline. Thus the scalar remains exact.
Zero excess implies every count is at most its baseline. Equal totals force
equality in every coordinate, so the previous tuple can be returned.

One remaining write can reduce `D` by at most one. If `D` exceeds the number
of writes left, stop checking and finish the transfers. Equality with the
remaining count must keep the check alive. For single writes or batches
with `2 × writes >= B` the implementation chooses plain live maintenance
up front. This is a work heuristic. It can miss a cancellation.

The method uses one forward pass, constant extra tracking space and no
list of touched bins. A batch can be a sized one-shot stream. If it is
already a replayable list, the reverse check is a strong competitor.

## What the counters show

The seven workloads use 4,096 rows. The first call is included. There are four
calls per script except for the two-call `late` and `buried` cases. The
last column counts tuple references copied by live, replay, log and surplus,
respectively. The comparison column counts accesses to the saved answer for
replay, log and surplus, in that order.

| Family | Seed | Bins | Writes | Moves | Saved comparisons | Tuple entries copied |
| --- | ---: | ---: | ---: | ---: | --- | --- |
| keep | 61757 | 1,024 | 96 | 0 | 0 / 0 / 0 | 1,024 / 1,024 / 1,024 / 1,024 |
| rotate | 71839 | 1,024 | 96 | 96 | 96 / 96 / 192 | 4,096 / 1,024 / 1,024 / 1,024 |
| mixed | 94117 | 1,024 | 192 | 6 | 192 / 6 / 12 | 4,096 / 1,024 / 1,024 / 1,024 |
| drift | 109903 | 1,024 | 96 | 96 | 3 / 3 / 102 | 4,096 / 4,096 / 4,096 / 4,096 |
| late | 126271 | 1,024 | 32 | 32 | 1 / 1 / 64 | 2,048 / 2,048 / 2,048 / 2,048 |
| buried | 163447 | 1,024 | 32 | 32 | 32 / 32 / 62 | 2,048 / 2,048 / 2,048 / 2,048 |
| tiny | 208697 | 4 | 96 | 96 | 12 / 12 / 0 | 16 / 4 / 4 / 16 |

On `keep`, revision changes preserve labels. The original guard reads 96
old labels and skips all three rebuilds without retaining mutable counts.
In the other fixtures its first check fails in every batch. It pays for the
same rebuilds as direct execution plus one old-label read per batch.

All four incremental controls retain `B` extra mutable count slots. Each
build zeroes `B` bins and scans and increments once per row. Each method
performs every slot write. Incremental controls also read and compare one
old label per write, then read and update two counters per move. Every
freeze copies `B` references. The harness gives each method its own shallow
input copy and retains all replies for verification.

Replay comparisons require a second visit to the relevant edits. Log
appends one ID per move and rereads IDs until it finds a surplus. Its peak
is 32 IDs on rotations and two on mixed batches. The tiny-bin comparison
reads live bins directly instead. The surplus method decrements a remaining
count per write and performs one scalar update and cutoff check per two
saved comparisons. It needs no extra live-bin reads for these checks.

## Where it loses

In `mixed`, two assignments exchange labels among 62 metadata updates in
each batch. The scalar avoids 192 rereads, but logging needs only two IDs
per batch. In `drift` every move goes to one destination. The scalar quits
after 17 of 32 moves per batch and saves no copies. In `late` the last
destination proves a difference immediately in reverse. Moving the one
unmatched transfer to the beginning in `buried` forces reverse checking
through all 32 writes. Plain live maintenance wins on additional checking
work whenever a new tuple is required anyway.

With `H` avoided snapshots, the saving over live is `H × B` reference copies.
That must pay for extra comparisons and bookkeeping. A tuple copy runs in
native code on CPython. These logical units imply no elapsed-time ratio.
Finding edits from full snapshots or establishing stable numeric categories
would add separate costs.

This combines established incremental count maintenance with the positive
part of a difference vector. It works for fixed-order category or occupancy
counts with unit transfers. Swapping the first two labels in `0, 1, 0, 1`
preserves all counts but changes their first-occurrence order. Insertions
that change total mass, weighted updates and order-dependent reports need
different proofs. No historical novelty or universal gain is assumed.
