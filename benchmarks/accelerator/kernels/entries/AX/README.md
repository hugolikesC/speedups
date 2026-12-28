# Delaying key and dependency indexes in a stream

The first nonempty frame runs the score and post functions in sequence. It
saves the keys and final values in order, up to the capacity. A complete
snapshot also saves the reply, so identical requests with unchanged fields
can skip ranking and both callbacks. A frame with at least 32 items uses a
temporary deduplication table if the first key occurs at least three times.
Zero capacity runs this direct path every time and retains only field state.

## When to build and retire

On a different request, the processor probes up to eight keys from the
shorter sequence. If at least half the distinct probes occur on the other
side, it builds a dictionary of final values. It skips this probe when the
saved prefix covers less than a quarter of the new length. Unchanged fields
allow the dictionary to start with the saved pairs, without callback replay.
A change on an otherwise identical request also triggers construction.

Watched streams defer recording reads until a field differs at an indexed
request. At this transition all untracked values are discarded. Subsequently
each field has a set of keys that read it. A hit needs only a dictionary
lookup. There is no separate cache for post inputs.

A warm index samples a changed order at stride `max(1, len(items) // 16)`.
If fewer than a third of probes hit, the
processor evaluates the request directly and leaves the index alone. Three
consecutive poor frames retire it. An indexed frame counts as poor when
new entries exceed half its positions. After retirement, two more nonempty
requests requiring computation run directly. These thresholds are heuristics.

## Exactness and costs

During bypasses and empty frames, the processor remembers each changed
field's value at the last admission. Restoring that value removes the pending
difference. Before indexed evaluation, every key associated with a still
changed field is invalidated. A surviving computation must follow its previous
branch because all its observed reads still agree. Repeated reads share one
link. Old branch links may cause extra invalidation. Overflow retains the
current prefix and intersects every posting set with the retained keys.

A full reply expands duplicates in input order. Ranking uses the first maximum,
a stable descending sort, or a heap ordered by score and negative position.
Later ties cannot displace the worst retained score. Equal positional values
allow reuse of the previous ranking even if the keys changed.

For n positions, F fields and capacity C, lookup and expansion take expected
O(n) work plus callbacks on misses, the supplied updates and visits to pending
fields and their posting lists. Direct execution can call both functions n
times. Recording each read costs one expected constant-time set insertion.
Overflow can scan O(F + (C + n)(1 + F)) entries including stale links.
Space in entries is O(F + C(1 + F)) between frames and O(F + (C + n)(1 + F))
during a frame. These bounds assume ordinary hashing and unit-cost integers.
Ranking costs O(n) for one winner, O(n log k) for the heap or O(n log n) for
sorting, with O(k) or O(n) extra space.

Cheap callbacks, frequent broad changes, misleading samples or a working set
just over capacity can make tracking costlier than direct evaluation. Distinct
keys sharing raw scores also repeat the post function. A runtime can adopt
the staged construction independently, keeping one ordered result first,
building the key table on evidence of reuse and enabling read tracing only
when the field state actually diverges.
