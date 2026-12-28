# Shared read sets and stable ranking of nearly equal scores

`make(score, post, initial, k, capacity)` creates one online processor.
Call `apply(items, changes)` for each frame. A plain stream uses `initial=None`.
A watched stream starts with a private field copy. A missing k requests every
final value in order. A positive k requests the winning position indices.

## Reuse across frames

The source dictionary maps each key directly to its final value. A separate
dictionary shares post results across equal raw scores. On a watched miss,
the processor records the set of fields actually read. Keys with the same
set share one list and one reverse index entry per field. The keys still
have individual answers. A hit needs no dependency traversal.

Each real field change selects all groups indexed by that field. The union
of selected groups is removed once before any new evaluation. If a key
survives, its first read would return the same value. Inductively every
subsequent branch and read must agree because the callback is deterministic.
A reevaluated key can join a different group. Repeated reads, different
read orders and empty read sets are safe.

In the checked 128-key example with capacity 128 and k of 127, 123 keys
read only the base, three also read a switch and an upper value, and two
also read the switch and a lower value. These three groups need seven
field-to-group links. Separate per-key subscriptions would need 138 links.
Changing the upper value invalidates exactly three keys. The next frame
can still reorder all positions.

## Decide which misses need tracing

On source overflow the last C distinct keys in the current frame survive,
or all current keys if fewer, where C is capacity. On the first miss in an
oversized watched frame, a reverse scan selects these keys. A miss outside
that set implies at least C other current keys, so eviction is certain.
It can use a direct field lookup and still serve duplicates within the
frame. This gives a runtime a way to limit tracing to at most C distinct
misses per frame, even when it must evaluate many more keys.

Post overflow retains the most recent ceiling of C/2 insertions. With zero
capacity both dictionaries are cleared after each frame. A fitting frame
can be replayed if its keys match and no group expired, since all its keys
survived trimming. Identical ordered final values also allow rank replay.

## Ranking and cost

For k of one, take the first maximum. Otherwise, for at least 64 positions,
a majority among three samples proposes a common score. An exact count
must confirm at least 15/16 coverage. Stably sort the higher exceptions,
emit equal positions as ascending ranges between exceptions, then stably
sort lower exceptions only if needed. This is the full stable order cut
at k. With n positions and e exceptions this costs O(n + e log(e+1) + k).
A failed guess falls back to a stable O(n log n) sort. Both thresholds
are heuristics. Scanning for exceptions can lose to an adaptive sort.

With expected constant-cost hashing and bounded integer operations, mapping
costs O(n) plus callback and tracing work on misses. Invalidation visits
edits, affected reverse links, expired signatures and their keys. Trimming
can scan the frame and rebuild surviving links. With F fields and D total
field memberships across distinct signatures, live persistent storage is
O(F + C + D), with D at most CF. Temporary source and post tables can add
O(n) entries. Huge integers increase comparison, hashing and storage costs.
Unique signatures, cheap cold calculations and broad edits can leave little
reuse to pay for tracing and rebuilding.

Run `python3 -B check.py` for hand and seeded comparisons with fresh
evaluation and sorted positions, plus cache and group consistency checks.
