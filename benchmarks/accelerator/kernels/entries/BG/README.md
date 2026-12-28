# Stable top-k with a reserve of ranked positions

The stream memoizes the complete score and post calculation by source key. A separate table shares the post step across different keys with equal raw scores. A gather visits every requested position in order. If the preceding frame fit and all its keys stayed resident, an equal input tuple can reuse the immutable answer until a source entry is invalidated.

## Changing fields

The stream copies the initial fields. For each watched miss it records the set of names actually read. Reverse links identify the cached keys affected by genuine replacements. It installs all replacements and removes those keys and their links before the gather. On an untouched path, every previous read still returns the same value, so determinism implies the same branches, later reads and result. A recomputed key records its new path even if the final value stays equal. Zero capacity skips this tracking and clears both temporary tables after each frame.

## A cutoff that survives demotions

Rank by the pair of final value and negated position, largest first. This makes the order strict even for repeated keys. Keep an exact leading segment with up to 32 spare positions beyond k. Its worst pair is the cutoff. Compare successive final values in blocks of 64, counting additions and removals as edits. A reordered request for an equal value at a position needs no rank update.

For sparse edits remove each changed old pair reaching the cutoff and admit every changed new pair reaching it. All unchanged outsiders are strictly below the cutoff. The survivors and admissions therefore form an exact leading segment whenever at least k remain. Keeping only its best entries preserves that property for the next frame. If fewer than k remain, or the edit budget is exceeded, select afresh. The budget is one edit per 32 positions, clamped to 3 through 64. These choices affect work only.

For example, if the cutoff is score 9 at position 6, a new 9 at position 3 qualifies and one at position 8 does not. A reserve entry can replace a demoted winner without finding the best excluded position. This certificate can sit after any deterministic projection in a production ranking pipeline. It needs only the final changes by position. A producer that already knows those changes could bypass the comparison scan.

For a frame just over capacity, retain only the projected prefix that fits. If the tail maximum ties the kth prefix score, every tied tail entry loses on position. A higher maximum triggers fresh selection over the prefix winners and the tail. No excluded prefix position can beat k prefix winners. Frames longer than twice capacity or with k above capacity use fresh selection throughout.

## Scans, costs and limits

Neither table evicts during a gather. Small overflows drop the newest insertions afterward. Once cumulative overflow reaches capacity, the table keeps its newest entries and rebuilds any reverse links. This can delay admission of a newly hot key. For complete scans of the same distinct keys under fixed settings, every resident source survives until its use in the scan. With capacity 12 the check sees zero missing keys before each warm scan of 11 keys and one before each warm scan of 13, including changes of direction. Splitting a scan across frames or changing fields can break this count.

With expected constant dictionary operations, gathering costs linear work in frame length plus the callback work on misses. Invalidation visits edits, affected reverse links and the paths being removed. A refresh copies up to capacity entries and relinks retained paths. Persistent storage covers the fields, two bounded tables, at most one frame of length up to capacity and the field links, at worst capacity times the field count. Temporary entries and read sets can grow with all distinct keys in a frame.

Rank comparison is linear in the prefix length in the worst case. At most eight pair changes use binary search and linear list shifts. Larger repairs sort the bounded candidate list. Fresh selection uses a linear maximum, a heap for small counts or stable sorting, at worst linearithmic work. Dense edits, broad dependencies and cheap callbacks can make bookkeeping cost more than direct evaluation.
