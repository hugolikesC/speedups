# Repairing editable intervals with state-specific summaries

`candidate.make` accepts the interval constructor as its first argument and
builds its own index. It assumes valid inputs, immutable items and results,
and deterministic callbacks obeying the ordered split law. The scanner gets
absolute offsets. The join must be associative with a two-sided identity.
No inverse or contribution equality is required.

## Scattered replacements

A query scans its partial ends and combines aligned interior spans from
left to right. The left exit state selects the right input state. A span
has one slot per possible state up to eight. For larger machines the slots
are shared modulo eight, with the full input state checked on every hit.
One validity mask covers the slots of a span.

Pages start near the requested width. For widths of at least 16 the index
rounds up to a multiple of four. A previously scanned page splits in half
when next needed after a sparse edit. A subsequent edit can split the
affected half again. Stable pages stay coarse. The first nonempty batch
copies the input tuple to a list. Repeated positions keep their final
replacement. Only identical objects permit skipping a write.

For each touched quarter, clear the masks from its deepest materialized
span upward. A clean parent needs both present children to have been
computed since the last change. Consequently an already invalid span
ends the walk, including where paths meet. Old records remain available
for repair. If the exit state agrees and the contribution is the identical
object, keep the old result pair. Two identical child pairs certify the
old parent join, even if the underlying records changed. This check
never compares or hashes an item or contribution.

Partial query answers have a separate 128-entry cache. Sorted changed
positions allow a binary search for overlap with each cached interval.
Changing at least half of the finest blocks drops the interval caches and
defers rebuilding through the next distinct read. Each changed position
also loses its own repetition cache. Clearing releases all summaries
while retaining the edited data.

## Repeated visits

At a fixed index, deterministic transitions eventually return to a state.
Record the finite prefix and one cycle, sharing single-step results across
starting states. Compose the prefix, binary powers of the whole cycle and
the required cycle remainder in order. The cycle prefixes are built from
the saved edges so that the initial transient is included just once.

For S states and count C, a cold walk takes at most min(S, C) scans and
O(min(S, C) + log(C+1)) joins. With the orbit known, a query takes at most
logarithmic work in C. There are at most 256 cached positions, eight walks
per position, 64 exact multi-step replies per position and 63 powers per
walk. Long orbits and alternating starting states can cost extra storage
and cause evictions.

## Work and limits

For B pages the interval tree has O(B) records with a bounded number of
slots each. These bounds count references, excluding the size of opaque
results. A cold query can scan the full requested length. Sparse invalidation
walks at most one logarithmic path per changed fine block. Recomputing a
different exit state may require a previously unseen right subtree. Fresh
but equal contributions also give no identity guarantee. Scans, tuple
slices, retained child pairs, sorting changes and releasing stale records
all cost work.

Run `python3 -B check.py /path/to/interval.py`. The diagnostics below count
scanner input positions and join calls, including setup on first use.

| Synthetic requests | Original positions | Candidate positions | Original joins | Candidate joins |
|---|---:|---:|---:|---:|
| Scattered edits | 12,800 | 5,888 | 342 | 79 |
| Dense edits | 45,056 | 45,056 | 0 | 63 |
| Repeated cycle | 31 | 31 | 1,950 | 101 |

The first two checks read 4,096 items initially and after each of ten
batches. The sparse case changes eight separated positions per batch and
retains the same minimum object and exit state. The dense case changes
256 positions and returns fresh sums. Initial indexing adds joins there.
The last check uses a 31-state cycle with counts 2⁶³−1, seven, zero and
2⁶³−1 again. The counts exclude Python dispatch and allocation costs.
