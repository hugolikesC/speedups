# Skip history by proving the state at a replay boundary

A requested counter may have hit a limit regardless of every earlier value
and every expensive decision in a recent window. Prove that once per
coordinate, then evaluate only the tail following that limit. Coordinates
and payload IDs can change completely between snapshots.

## Contract

`solve(rows, requests, cap, seed, delta, method="pull", budget=64)` returns
an ordered list including duplicate requests, plus work counters. Use a
stable, random-access snapshot of chronological `Update(start, stop, low,
high, payload)` rows and a sequence of integer coordinates. For each key
`k`, start at `seed(k)` in `[0, cap]`. For each row covering `start <= k < stop`
set

    x = min(cap, max(0, x + delta(row, k)))

Use exact integers, positive capacity and a nonnegative row budget.
`low <= delta(row, k) <= high` must hold for every covered key. Bounds must
be available cheaply. In the demo the rule adds a bias and one point per
successful test among twelve, so its bounds come directly from its form.
Callbacks must be pure and total. Only final requested values are observable.

Applications include clipped channel adjustments on selected pixels, stock
levels after site-specific shipments and withdrawals with overflow discarded,
and capped credits after account-specific eligibility rules. Each needs
independent keys and bounds on the adjustment. Cross-key transfers,
state-dependent eligibility, observed intermediate events and clamping only
after summing break this contract.

## Backward test and deferred replay

Maintain a sorted list of unresolved distinct requests. In each of at most
`budget` rows from the end, binary search the upper edge of the range and
visit only live matches in descending rank. Deleting a match preserves
all lower positions.

For each key, let `top` be a sufficient minimum input forcing the suffix to
end at capacity. Let `bottom` be a sufficient maximum forcing zero. The empty
suffix starts at `(cap, 0)`. Pulling one row backward subtracts its low
bound from a possible top requirement and its high bound from a possible
bottom requirement. For example, with `0 < top <= cap`, a clipped sum reaches
at least `top` exactly when the unclipped sum does. The opposite inequality
holds for `0 <= bottom < cap`. Induction gives the certificates even when
actual deltas are correlated.

A top requirement above capacity or a bottom requirement below zero is
impossible in the clipped domain and stays disabled. A top at most zero
or bottom at least capacity proves the answer for every earlier state.
If both tests become impossible at row `j`, try once more with empty suffix
ending **before** `j`. Success proves a checkpoint. Replay starts at `j`,
including the row that defeated the first test. For instance five updates
in `[20,32]` force capacity 100 from any initial state. A final adjustment
in `[-6,6]` then needs at most one evaluation.

A second failure retires the key to direct replay. Budget exhaustion also
falls back. Only a complete pass permits testing surviving requirements on
the seed. Replay from the earliest required row skips each checkpointed
key until its own cut. No per-row decisions persist.

## Controls and evidence

Run `python3 -B experiment.py` and `python3 -B check.py` in this directory.
Direct replay already restricts work to the same keys and skips evaluating
a known delta or a pointwise forced limit. Two stronger controls propagate
a forward interval by adding the respective bounds and clipping. Both
retain the latest singleton checkpoint. `bounds` starts with known seeds
and reads everything. `tail` starts with the full state interval over only
the last 64 rows. All methods compare complete output lists.

Each cell below gives **delta calls / total row visits**, including proof
and replay. Each case aggregates three snapshots, each with 10 requests
for 8 distinct keys among 1,048,576 possible labels, 4,096 distinct singleton
updates, 64 broad updates and a varying tail. Each delta call performs 12
periodic tests. These counts describe synthetic inputs, without timings.

| Tail | direct | bounds | tail | pull |
| --- | ---: | ---: | ---: | ---: |
| Opposite saturated halves | 1584 / 12510 | 0 / 12510 | 0 / 192 | 0 / 30 |
| One uncertain ending on two keys | 1590 / 12513 | 6 / 12519 | 6 / 198 | 6 / 36 |
| Another uncertain row on one key | 1593 / 12516 | 9 / 12525 | 9 / 201 | 211 / 12552 |
| Two uncertain rows on all keys | 1584 / 12486 | 1584 / 24972 | 1584 / 12678 | 1584 / 12492 |
| 100 positive steps requiring a longer proof | 1803 / 12780 | 0 / 12780 | 1803 / 12972 | 1803 / 12972 |

In the second case pull used 33 proof rows, 126 proof matches, 3 replay
rows, 6 replay matches, 249 range comparisons, no seed loads and no list
shifts. Direct used 1,662 replay matches, 54,509 range comparisons and 24
seed loads. The third case exposes the cost of the one-restart limit.
In the fourth case both tests fail twice within two rows per snapshot.
The final case spends 1,536 extra proof matches without saving a call.

## Costs and limits

For `q` requests and `u` distinct keys, common setup hashes `q` keys and
sorts `u`, with expected work `O(q + u log(u+1))`. Restoration takes `q`
lookups. Additional state is `O(u)` words excluding output, assuming bounded
integers and ordinary dictionary costs. No index over all labels or cache
across calls is required. Reading `v` rows with `h` matches costs
`O(v log(u+1) + h)` plus callback costs and at most `u(u-1)/2` list shifts.
The counters report range comparisons separately from setup. Replay matches
include bypassed hits. Input generation and existing snapshot storage are
common to all methods. Copying a stream to enable reverse access would
add linear space and work.

Use the shortcut when avoided callback, seed and replay costs exceed
proof reads, matching, state maintenance and any bound construction.
Use `method="direct"` for loose bounds or cheap work. A small fixed budget
limits risk when reverse reads are cheap. Tighten bounds only if their
production pays for itself. Summing
deltas is unsafe. From zero with cap 100, applying -100 then +100 gives
100, while clamping the sum gives zero.

This combines familiar weakest-precondition reasoning, interval propagation,
saturation arithmetic, demand filtering and replay from checkpoints.
The comparison makes no novelty claim.
