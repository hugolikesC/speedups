# Switching between direct batches and indexed reuse

Call `make(score, post, initial, k, capacity)` once and pass each new frame
to `apply(items, changes)`. Use `None` for an unwatched state or for an
unranked output. Scores and the second transformation must be deterministic
and free of side effects. The processor copies the initial fields.

## Two independent decisions

The source stage stores finished values by item. Its misses go to a second
stage that can share the transformation across equal raw scores. Each stage
samples up to eight positions at each end. At least one eighth duplicates
or a comparable fraction of sampled keys already indexed favours reuse.
An indexed batch counts actual hits as its length less the number of new
keys evaluated. Saving at least one call in eight favours indexing the next
batch even when its sample would miss the repeats. Field edits can override
that preference.

A direct batch saves a bounded prefix of inputs and outputs. Building its
dictionary waits until there is evidence of reuse. When the prefix covers
at least one eighth of the new batch length, the stage looks for any of its
first eight keys anywhere in the new input. This detects a shuffle even
when both batches are internally distinct. On a warm index a missing key
gets a temporary marker, so repeated occurrences queue only one evaluation.
A second gather restores the current order if there were misses.

For example, the switch check starts with 37 distinct keys mapping to four
raw scores. It rotates the keys and then inserts three positions containing
two new keys. With room for 64 entries these 114 positions require 39 score
calls and four transformations. A direct loop would call each 114 times.
These figures exclude indexing and allocation costs.

## Changing fields and tied positions

All replacements take effect first. Any real edit invalidates untraced
source answers. If indexing is worthwhile at that point, each admitted
key records the fields it reads. Changing one removes its readers and
their old dependencies. If every recorded read stays equal, determinism
forces the same branches and result. An edit that empties the index delays
speculative tracking for three later changed snapshots. Duplicate samples
can still trigger grouping. None of these choices affect correctness.

The same items in the same order can replay an immutable answer when no
entries are invalidated. With at most two invalidated keys and the same
order, the previous winners survive if no winner was
invalidated and no changed loser beats the last winner. A tie uses the
earliest current occurrence of that key.

For small k a previous grade at rank 2k supplies a tentative cutoff. Keep
all positions strictly above it and the first k at equality. If at least k
survive, a stable descending sort of the higher positions followed by the
ties is sufficient. Otherwise sort the whole row. This test works after
arbitrary insertions, deletions and reorders. All comparisons use final
values and duplicates stay separate.

## Costs and limits

For n positions, c entries and f fields, setup copies f fields. Each stage
uses expected linear work in n for sampling, probing and gathering under
ordinary hash costs. Overflow can also visit c old keys. Tracking pays for
reads and for removing the dependency edges of invalidated or evicted
keys. The two bounded indexes, retained rows and fields use O(c + f) space
plus the dependency graph, up to c times f edges. Frame scratch includes
O(n) temporary entries. Zero capacity permits within-frame grouping only.

Selection costs O(n + h log h) when the cutoff works with h strictly higher
positions, and O(n log n) in the worst case. Disjoint batches can pay for
a fruitless probe, a phase change can waste an indexed batch, and a dense
edit can discard all tracking. Cheap functions may cost less than this
maintenance. A runtime can adopt deferred indexing and separate hit feedback
at each stage without needing any facts about the callbacks' arithmetic.

Run `python3 -B check.py` for hand examples, direct differential checks,
changing branches, capacity checks and tie cases. Success is silent.
