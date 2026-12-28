# Repairing a changing map or ranked view

Each stream has private fields and two bounded dictionaries. One maps a
source key to its final value. The other maps the integer passed to the
postprocessor to its result. A source miss records the distinct fields
read, with reverse links from those fields to the key. All replacements
take effect before any computation. A real change invalidates each
affected key once. If none of a key's reads changed, determinism gives
the same sequence of reads and the same answer. A recomputation replaces
the links even when rounding leaves the final value unchanged.

## From rewrites to small edits

A fitting frame retains its input tuple. Equal requests with no invalidated
keys return the previous immutable answer. Otherwise, exact tuple slices
of up to 128 positions locate changed blocks. A bounded iterator extracts
mismatching positions, including length changes at the tail. The edit
budget is roughly one sixteenth of the shorter frame, clamped to 4 through
48. Over budget, or with many invalidations before a full position index
exists, the stream gathers the current values again.

Rewrites build no position index. When a watched key's result changes,
native tuple searches can locate its occurrences on demand. Editing a
slot discards any partial lists for the departing and arriving keys.
Once the partial index and invalidations involve more than eight keys
the stream can build a complete inverse index. Subsequent sparse edits
maintain its sorted position lists by binary search and insertion or
deletion. A full map patches edited slots and fans each changed value
out to its positions. An unchanged sparse map reuses its answer tuple.

## A bounded repair for ranked output

Keep an exact leading prefix of up to W = k + max(8, floor(k / 2))
positions. Its cutoff is the last retained pair (negative score, index).
During repairs consider the surviving prefix positions, edits meeting the
old cutoff and the first W current occurrences of each changed key that
could qualify. Recheck these positions against the old cutoff.

An unaffected position outside the old prefix was worse than the cutoff.
An omitted duplicate has W earlier positions with exactly its new score.
If that duplicate qualifies, all W of those positions qualify and beat it
on the tie rule. Thus the first W qualifying candidates are an exact
prefix, possibly shorter if fewer qualify. With at least k survivors,
return the first k and retain that prefix and its new cutoff. Otherwise
rebuild from the entire current frame. This rule also applies after
appends and truncations.

The duplicate bound transfers independently to any runtime ranking
positions by a shared value and breaking ties by position. A key repeated
a thousand times can contribute at most its first eighteen occurrences
to a prefix of eighteen. Locating those positions still costs work.

## Costs and limits

For n positions, tuple comparison, slice discovery and a cold occurrence
search can each inspect O(n) references. A changed full map still copies
n output references. With a warm index, sparse repairs visit the edits
and relevant occurrences. Sorted list updates can shift a long run of
duplicates. A rank repair with c candidates costs O(c log c) for sorting.
Frequent loss of the prefix or a large k can favor simply ranking all n
positions. A full gather uses O(n) lookups and a full sort costs O(n log n).
These bounds assume ordinary integer costs and expected dictionary access.

Invalidation visits the changed fields' reverse links and detaches the old
reads of invalidated keys. Add callback work on misses. For capacity C,
F fields and E retained key-field links, persistent storage is O(F + C + E),
with E at most C times F. Compaction can copy a whole cache and its links.
Oversized frames keep no ordered view. Temporary dictionaries can hold
all distinct keys, post inputs and their dependencies in a frame. Capacity
zero uses only frame-local sharing and retains field values between calls.

Run check.py for independent replay, capacity checks and retained replies
through rewrites, sparse edits and exact repeats.
