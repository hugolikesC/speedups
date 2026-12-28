# Reusing results by grouping observed field reads

The stream accepts complete ordered batches of integer keys. It applies
absolute field replacements first. A key maps to the postprocessed score.
The optional ranking returns positions, including separate positions for
duplicate keys. Each stream owns its field copy and both caches.

## One subscription per distinct read set

On a watched miss the reader collects field names in a set. Keys that
read exactly the same set share a group. The reverse index links each
field to its groups. For example, 64 keys reading three identical fields
need three reverse links and 64 group memberships. Their scores may all
differ.

Ignore no-op replacements. When fewer fields change than there are groups,
take the union of their subscriptions. Otherwise test each read set for
intersection with the changes. Remove affected groups. If all groups
expire, discard the whole value index.

If none of a key's previously read fields changed, its first read gives
the same value. By determinism every subsequent read and branch also
agrees. A miss discovers the new read set even if rounding leaves the
answer unchanged. Repeated reads create only one subscription per field
and group. A key that read nothing has an empty set.

## Avoid building an index that is about to expire

When a rewrite changes at least half the fields and invalidates at least
half the cached keys, new misses use ordinary field lookups. They form
one implicit group depending conservatively on every field. This group
is exactly the complement of the explicitly indexed keys. It needs no
membership list. Unchanged frames can still reuse it.

At the next real edit, preserve only keys in unaffected explicit groups.
An empty survivor set permits a bulk clear. Sparse edits restore precise
tracing immediately for new evaluations. This switch transfers to other
runtimes with exact dependency tracking. It can waste work if a burst
ends after one rewrite or if the affected keys actually ignore most fields.

## Repeated layouts

Retain a layout only if it fits the capacity. With the same ordered keys
and no invalidations, return the previous tuple. If at most one quarter
as many keys expire as there are positions, build a key-to-positions map
on first use and patch all occurrences. Full replies are immutable.
Ranked replies use a separate mutable score vector.

For a small patch, consider the previous winners and positions with changed
final scores. Every omitted position still loses to the previous last
winner's old score and position. If at least k candidates still reach
that boundary, sorting those candidates gives the exact answer. Otherwise
rank the full frame. Position order breaks score ties in every path.

## Bounds and limits

Let C be capacity, F the field count and D the sum of the sizes of the
distinct retained field sets. Live retained entries use O(F + C + D)
references, with D at most CF. For n requests, temporary storage includes
O(n + F) references plus up to F links per newly admitted key, at most
min(n, C) such keys. Counts assume ordinary hash behavior and exclude
the storage and arithmetic costs of arbitrary-size integers.

A gather visits n positions and evaluates each missing key at most once.
A separate cache shares postprocessing by raw score. Precise tracing adds
work per field read. Invalidation pays for subscriptions visited, links
removed and keys dropped, or for scanning the signatures. Recovering the
survivors of a broad rewrite can cost O(C + D). Comparing equal tuples
and copying a changed full reply can each cost O(n). Full ranking costs
at most O(n log n). Many distinct read sets, cheap callbacks or constant
capacity pressure can outweigh the savings.

On overflow keep the first C distinct keys of the current frame. They
contain at most C misses in request order, so later misses need no trace.
A sparse patch already fits. Post overflow retains the most recently
inserted C distinct raw scores. At zero capacity all temporary entries
are released after each call.

Run `python3 -B check.py` for direct comparisons, capacity checks, dynamic
branches, rewrite and sparse phases, repeated frames and retained replies.
