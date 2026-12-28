# Incremental replies for changing batches

Use `kernel.make(score, post, initial, k, capacity)`. Each
`apply(items, changes)` installs field replacements and returns a tuple.
Use `initial=None` for unary scoring or a dictionary for scoring with a field
reader. With `k=None` the reply contains all final values in input order.
A positive k selects positions by decreasing final value, then earlier index.

## Reuse and fan-out

Keep one order that fits the capacity. Oversized frames and up to two short
detours below a quarter of its length use temporary dictionaries. They share
cached results and queue any changes to the retained order. A repetitive
oversized frame can reclaim spare slots. A scan with more distinct keys than
capacity and fewer than half its positions repeated leaves those slots intact.

Each cached key records the fields actually read. A changed field invalidates
its readers through a reverse index. Unchanged reads imply the same decisions
and hence the same read path. Re-evaluation replaces the edges even when the
final value stays equal. A separate cache shares postprocessing across keys.

A new layout starts without occurrence lists. The first few repairs use
native tuple searches, then build an index if needed. Small substitutions
and tail edits move only their affected occurrences. Dense changes use a
fresh gather. In one check, 32 keys occur four times each. Changing field 7
refreshes one key and patches positions 7, 39, 71 and 103. The new immutable
tuple still costs 128 reference copies.

## A transferable top-k rule

A key's first position is its best ranked occurrence. Keep up to
`max(12, 2*k)` such heads ordered by score and position. Remember the worst
retained pair. Remove outdated heads and admit changed heads meeting this
bound. Every omitted head ranks below it. Tighten the bound after trimming
and refill from all keys if fewer than k heads remain while some are omitted.
With k retained heads, k positions already outrank every omitted key.

Expand heads in score order, merging tied occurrence lists by position.
On very repetitive inputs the index can stop at k occurrences per key.
Any later occurrence has k earlier siblings. Deletions can expose a new
sibling, so rediscover an edited key's truncated prefix. This rule also
works when a runtime receives explicit position edits.

## Costs and limits

With ordinary hashing, grouping n sites costs O(n). Each distinct key
needs at most one score call per frame. Invalidation visits the incident
edges of changed fields. Refresh pays for removing and recording reads.
Once indexed, sparse patches visit edits and changed fan-out. For q touched
keys a rank repair costs O((q+k) log(k+1)) after position maintenance,
unless a refill visits all distinct keys. Cold ranking or a large k can
cost O(n log n).

Reusing the same tuple object avoids comparison. Equal copies, block
comparisons to discover edits, index construction and shifts in long
lists can take linear work. Eviction can sweep the cache. Cheap unique
scores, broad changes or frequent new orders may favor direct evaluation.

For capacity C and F fields, retained storage is O(C+F+E) live entries
with E distinct key-field edges, at most C times F. Hash tables can retain
spare space from earlier peaks. Temporary grouping, ranking and eviction
can use O(n+C) more entries, plus any new read edges. Zero capacity retains
only fields and fixed bookkeeping. Integer size and collisions affect costs.

Run `python3 -B check.py` for deterministic differential checks against
direct scoring and sorted positions, including saved replies, input
preservation, capacity bounds and index invariants.
