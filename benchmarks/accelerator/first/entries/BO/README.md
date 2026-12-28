# Stream a batch and repair later rankings

Each run starts empty. A fresh plain span feeds one map directly into the next and consumes the result once. A watched span uses a generator with the current field lookup. Neither path materializes a sequence of raw scores. If the first 32 positions contain at most 20 distinct items, the span instead pays for a dictionary of unique keys and a table of their final values. Looking up every original item preserves order and duplicates. This sample affects cost only.

## Repeated layouts

Field replacements take effect before the frame. If no value changed, equal inputs can share their immutable reply. On an edit to the items alone, equal blocks of 32 positions from either end keep their old values. The middle runs through the ordinary batch path. Matching from the right also works after a length change because scoring depends only on the item and current fields. In that case ranking starts fresh.

A stable layout of at least 32 items can acquire a field index on an actual edit. At most a quarter of the fields may have changed and at least four frames including this one must remain. That frame pays for a complete pass recording field readers by position and a private list of final values. Subsequent changes refresh the union of positions subscribed to changed fields. If more than half the positions are affected, the index is dropped for that layout.

An untouched position would observe the same answers to all previous reads. Determinism therefore gives the same branches, later reads and final score. Refreshing a position records its new reads even when its score stays equal. Old subscriptions on unchanged fields may cause extra refreshes. Moving any item discards the index. Only immutable tuples escape the run.

## Ranking

With a fixed layout, edits entirely below the old cutoff cannot change the winners. For a small affected set, rank the previous winners together with all potentially changed positions. Start in ascending position order and stably sort by decreasing final score. Every omitted position still trails the old last winner. The reduced result is sufficient if its last winner beats or ties that old cutoff, including the position tie break. Otherwise a full selection is necessary. For example, replacing the old last winner with a later position at the same score can expose an earlier tied position outside the pool.

## Costs and limits

For n items, a fresh pass takes linear work plus callback costs under ordinary hashing. Equal-end detection and copying can still be linear. The watched index can hold up to n times the field count in subscriptions. Building it can cost more than it saves for cheap callbacks, frequent layout changes or a shared field read almost everywhere. A sparse update visits the affected subscriptions and recomputes each affected position once. Changed full replies still require copying n entries.

A pool of p positions costs O(p log p) to sort and may still require fallback. Full ranking takes O(n log n) work or a linear scan for one winner. Scratch space is linear in frame size plus fields and subscriptions, apart from retained replies. Scattered edits can defeat both end matches. A repetitive prefix can trigger unnecessary table construction. Large integers and hash collisions can also raise costs. The thresholds are heuristics.
