# Stable top k from repeated keys and block maxima

Each call starts with empty caches. The first frame uses only its own items
and the current fields. With no edits, an exact match to the preceding
item tuple reuses its immutable reply. Any edit clears cached grades before
evaluation, even if it only touches a field that nobody reads. This keeps
conditional and repeated reads correct without tracking dependencies.

## When a key can settle the ranking

For frames of at least 24 items, inspect up to 48 items at each end, using
the whole tuple when it fits in 96 positions. If at least one eighth of
the sample repeats, consider caching the final grade by input integer.
This threshold is a heuristic. A uniform sample requires a full count
before treating all positions as equal. A uniform frame can return the
first k positions without scoring, or repeat a single evaluation for the
full output.

Other frames with apparent repetition share a lazily created 1,024-entry
LRU cache within the call. For a small sampled key set, check that every
item belongs to it before ranking its distinct keys. An unseen key in the
middle could otherwise win. If all grades tie, return the first k indices.
If one key alone has the best grade and occurs at least k times, take its
first k occurrences. If neither test resolves the ranking, the cached
grades are still available when expanding the frame in order. Frames
without apparent repetition go directly through the two callbacks.

## Why whole blocks can be skipped

For one winner, take the first occurrence of the maximum. For k greater
than one and at least 64 items per winner, partition the grades into
contiguous blocks. Rank the blocks by decreasing maximum, breaking ties
in original order. Each excluded block has k earlier-ranked blocks. Each
of those supplies a position with a higher grade or an equal grade at an
earlier index. No position in the excluded block can win.

If k blocks attain the global maximum, the first k occurrences settle the
answer. Each search resumes after the last match, so their ranges never
overlap. Otherwise restore the retained blocks to original position order
before stable sorting their positions. This matters when an early block
and a later block share a lower grade but the later block has a higher
maximum. For denser selections the implementation uses a full stable
sort, with a maximum-count shortcut at eight or more items per winner.

For example, with 2,048 grades and eight winners, the block width is 32.
The general block path reads all grades, sorts 64 maxima and sorts at
most 256 positions. All original positions remain eligible through the
maximum test, including the last partial block on uneven inputs.

## Costs and limits

For n grades the width is proportional to the square root of n/k. Both
the block count and the number of retained positions are O(sqrt(nk)).
The block path takes O(n + sqrt(nk) log(nk)) work in unit-cost operations.
The dense path takes at most O(n log n). Temporary storage is linear in
frame length plus the field state and bounded cache, apart from saved
replies. These bounds exclude callback costs and assume ordinary integer
hashing. Long integers and hash collisions can add substantial work.

Repeated ends may hide a unique interior, and unique ends may hide useful
repetition. A cycle longer than the cache can evict every useful entry.
Many tied keys with too few maximum occurrences can force both a coverage
scan and a sort. Frequent edits discard reusable grades. For cheap
callbacks, short inputs or ordered data, direct evaluation and a stable
sort can cost less than the extra decisions.

Run `python3 -B -bb check.py` for a differential check against evaluating
every position and sorting by negative grade and ascending index. Cases
include unseen middle winners, partial blocks, ties, cache eviction,
colliding integers, field switches and seeded random jobs.
