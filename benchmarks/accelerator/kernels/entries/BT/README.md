# Delayed position indexing for rankings with many ties

`make(score, post, initial, k, capacity)` creates an online processor.
Each `apply(items, changes)` returns an immutable tuple after all field
replacements. A missing initial dictionary selects plain scoring.
With a dictionary, the scorer reads current values through a callback.
A missing k requests all final values in input order. Otherwise the
result contains k positions in decreasing final value and increasing
position within ties.

## Pay for an index after reuse

The first visit maps keys through a dictionary that computes a missing
value once. A separate dictionary shares postprocessing across different
keys that obtain the same raw score. For a cacheable order the processor
keeps the final vector and reply. An unchanged order with no pending
invalidations needs no projection or ranking.

Only repeated repairs earn a position index. For orders of at least 64
positions, a repair affecting at most one key per eight positions earns
one credit, capped at three. Other repairs remove two credits, down to
zero. At three the processor builds a key-to-position map. Unique keys
need just one integer each. Repeated keys get lists of all their positions.
At zero the index is discarded. The thresholds are heuristics.

One visit to another order can leave this index dormant. Invalidations
continue accumulating, including keys evaluated again during that visit.
On return the stored vector is repaired against current values. A second
consecutive different order or capacity pressure releases the old frame.
This policy can waste work when orders alternate indefinitely.

## Repairing a ranked result

Record the previous kth value and position before patching any scores.
If every changed position ranks below that pair both before and after
the edit, all old winners and their order survive. For a repeated key
it suffices to check the larger of its old and new scores at its earliest
position. Update the vector even if the reply survives.

For a large tie, keep the common value and a set of all exceptional
positions. A small sample suggests a value. A full count must confirm
at least seven eighths of the positions before admission. Sort exceptions
by position, then stably sort the higher ones by decreasing score. Fill
remaining seats by copying slices of consecutive ordinary indices between
exceptions. If needed, append the lower exceptions in the same stable
score order. These are exactly the three consecutive sections of a
stable full sort. For example, scores `(5, 1, 5, 9, 5, 9)` give positions
`(3, 5, 0, 2, 4, 1)` with 5 as the common value.

Above one quarter exceptions the processor uses ordinary selection.
Two such ranking decisions trigger reconsideration of the common value.
Without a common value, another survey becomes eligible after a quarter
of a frame of position changes. Dense selection uses a maximum, heap
or stable sort according to k, with a direct result for all ties.

## Dependencies, costs and limits

Every watched read subscribes the source key to that field. An effective
change removes its subscribers from the source cache. If all observed
fields are unchanged, deterministic control flow repeats the same reads.
Recomputation registers the new branch. A stale subscription on a field
no longer used can only cause extra work.

For capacity C and F fields, persistent storage is O(F + C + E), with
at most E = FC field-to-key memberships. Invalid keys still named by
subscriptions count toward C. On overflow the processor retains keys
from the first C current positions and intersects subscriptions with
that set. Post entries have a separate C limit. At zero capacity both
maps are temporary and only the field values survive as data.

For n positions the dense map and position build each take O(n) expected
dictionary work. Even a cache hit can compare n input keys. A repair
visits invalidated subscriptions, pending keys and changed occurrences,
plus callback work. With e exceptions the sparse ranking costs
O(e log(e + 1) + k), including output. Dense sorting can cost O(n log n).
Overflow cleanup can scan the subscription graph. These bounds assume
ordinary hashing and unit-cost integer operations. Wide changes, short
sessions and cheap callbacks can favor a fresh pass.

A runtime can adopt the credit rule and one-order grace period separately
from ranking. The key requirement is to preserve invalidations while an
index is dormant, even if another evaluation repopulates the source cache.

Run `python3 -B check.py` for direct replay, stable sorting, capacity and
lifetime checks, plus exhaustive five-position exception merges.
