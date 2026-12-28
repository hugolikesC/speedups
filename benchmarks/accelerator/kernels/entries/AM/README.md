# Build field indexes after enough unrelated scans

Use `make(score, post, initial, k, capacity)` to create one stream. Its
`apply(items, changes)` method returns an immutable tuple. The same loop
handles plain and watched scores, with either full output or ranked
positions. A source cache stores the final value per key. A separate
cache shares the postprocessing of equal raw scores.

## Group by actual reads

For a watched miss, record the names read in order of first use. Repeated
reads create no extra entries. Keys with the same sequence share one
membership list, even if their scores differ. Keys that read nothing need
no list. A directory initially records just which field names occur.

Apply all replacements before running callbacks. Ignore equal replacements
and skip invalidation for fields outside the directory. For other changes,
scan the distinct paths and empty each intersecting list. A disjoint path
contributes its length to a running count of unrelated field tests. Once
that count reaches twice the number of stored path entries, build reverse
links on the next relevant update. Broad updates can still scan paths if
following the links would revisit many lists. This threshold is a work
heuristic.

Empty lists stay linked. If a routing switch changes back, returning keys
can refill the original list. Rebuild without empty lists only when they
outnumber live lists by more than eight. The links point to lists, never
to retired keys. Clearing a list on the first hit also prevents duplicate
invalidation when several of its fields change together.

For example, one check has 12 paths, each reading a routing field and one
branch field twice. There are 24 distinct path entries. A write to one
branch tests 11 unrelated paths, adding 22 to the count. Three such scans
justify the index, and the fourth write uses it. Changes to a never-read
field earn no credits.

This works for conditional reads because an unchanged path returns the
same replies in sequence. Determinism forces the same next read, including
every repeat, and the same final score. A changed routing value discards
that guarantee and the next evaluation records the new path.

## Repairing a repeated order

A repeated input first needs a membership set when a cached path is
invalidated. Compare the affected keys after postprocessing. For a ranked
answer, changes entirely below the old winning score floor cannot affect
the result. After two sparse repair opportunities in a sufficiently large
unchanged layout, the next one builds key-to-position lists. Reordering
discards those lists. A full reply can now be copied and patched.

For ranked repair, keep unchanged winners and add changed positions that
beat or tie the old last winner under the complete score and position
ordering. Only the first k copies of any changed key are needed because
all later copies lose to those k. If at least k candidates qualify,
unchanged losers cannot enter. Otherwise select again across the entire
frame. Large repairs also use full selection. Stable descending selection
keeps the earliest position on ties.

## Costs and limits

With F fields, capacity C and E stored path entries, persistent space is
O(F + C + E) references. There are at most 2C + 8 paths of length at most
F. A retained order and its position lists cover at most C positions.
On source overflow keep the distinct keys in the last C positions and
filter all memberships. Post overflow keeps half a cache of recent inserts.
Zero capacity disables paths and retained frames and clears both value
caches after each call.

An update costs a pass over replacements, then at most O(E) path tests
or link visits plus the invalidated keys. Building or compacting links
also costs O(E) work. A fresh gather takes linear work in frame length n
plus callbacks and recorded reads. Each distinct source miss and each
distinct post miss is computed once within that frame. Full selection
costs at most O(n log n). A small ranked candidate pool of size p costs
O(p log p) to sort after finding candidates. Equality of successive
orders, building positions and copying full output can each cost O(n).
Temporary storage includes the current frame and its new paths. Bounds
assume ordinary hash costs and exclude integer arithmetic costs inside
callbacks.

Short streams with cheap callbacks may not repay even path collection.
Frequent reordering loses the position index. Many distinct paths or
repeated capacity overflow can make filtering and rebuilding expensive.
The reusable policy is to charge reverse indexing to unrelated scans
already observed and let temporary changes reuse the same routing lists.
