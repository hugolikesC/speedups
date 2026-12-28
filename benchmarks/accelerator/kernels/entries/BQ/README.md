# Tracking conditional reads and ranking a large tied group

`make(score, post, initial, k, capacity)` returns a stream with `apply(items, changes)`. An initial dictionary enables field reads. Passing `None` selects an ordinary map. Without k the stream returns every mapped value in input order. With k it returns the leading positions by decreasing final value, breaking ties by increasing position.

## Recording the path actually taken

Each field has a set of subscribed keys. One reader per frame records each new edge directly in that set. On first insertion it also saves a reference to the set in the key's dependency list. A repeated read finds the existing edge. Removing a key takes work proportional to its distinct fields.

All replacements take effect before scoring. The stream takes the union of subscribers to fields whose values changed, then removes those keys and their old edges. Replaying an unaffected key would give identical replies to every read and hence make the same next read or return the same score. This follows inductively from determinism, even when a reply chooses the next field.

An invalidated key needed in the frame receives fresh subscriptions even when its final value stays equal. For example, a switch can select the right input in place of an equal left input. An edit to the right must now trigger scoring. The post stage separately caches results by raw score.

## Ranking sparse exceptions

A retained watched frame maps each key to its positions. On an equal layout only changed final values need position updates. A change entirely below the previous kth cutoff can leave the reply intact. The test compares the larger of the old and new scores and the key's earliest position with the previous cutoff. If every change misses that cutoff, no winner moved and no challenger entered.

For a dominant score with at most one exception per 32 positions, the ranker keeps a set of exceptional positions. It verifies a candidate by counting. If the middle position is itself rare, the median of any 2e + 1 positions must be the dominant score when at most e exceptions exist. A failed check falls back to ordinary selection.

Sort the exceptional positions first by index. Stable score sorting then orders those above the common score. Slices of the original index sequence between exceptions supply the tied middle in increasing order. If more positions are needed, stable score sorting supplies the lower exceptions. This avoids negating large scores and keeps duplicate items distinct.

For example, among 160 tied positions with k equal to 159, promoting position 80 puts it first. Two slices supply positions 0 through 79 and 81 through 158. Lowering position 159 next leaves the answer unchanged. The subscription and exception updates still take effect.

## Costs and limits

For capacity C and F fields, the stream retains O(F + C + E) live references for E key-field edges. Subscription sets may keep space for earlier entries, up to O(F times C) slots in total. Each cache holds at most C keys. An oversized frame uses temporary maps and retains no ordered layout. If the source cache overflows, only the first C distinct current keys survive. Post eviction follows insertion order. A queue makes a single post eviction constant work on average. Large overflows trigger compaction. Zero capacity retains only field data between frames.

New layouts require a scan. Comparing equal tuples can also examine all n items. Invalidation visits the changed fields, their subscribers and the old edges of the invalidated keys. Cache trimming can visit the full cache. With an established sparse index and r exceptions, assembling a changed ranking costs O(r log(r + 1) + k) in addition to the affected position updates. Discovering a new dominant score requires counting and may sort a sample. Dense ranking uses a heap for small k or a stable full sort. These bounds assume ordinary hash and integer costs.

Broad edits, frequent reordering or cheap callbacks can leave little work to save. The most transferable separation is to refresh dependencies on every invalidation while propagating only changed final values to the output stage. The two tests are independent.

Run `python3 -B check.py` for direct comparisons, retained answer checks and subscription and capacity invariants.
