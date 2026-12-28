# Sharing dependency checks across keys

`make(score, post, initial, k, capacity)` builds an online processor. Each call to `apply(items, changes)` returns an immutable tuple of final values or the best k positions. The processor copies the initial fields and applies all replacements before scoring. Zero capacity selects direct evaluation.

## Sharing the work

The source dictionary stores final integers. Looking up a hit needs no dependency check at that position. A miss computes the score and applies the transformation immediately. This avoids managing a second dictionary for cheap transformations. No raw scores persist.

On a watched miss the reader records distinct fields. Keys with equal read sets share a list and one reverse link per field. Consecutive equal sets also share the last group lookup. A change visits only subscribers to fields whose values actually changed. Each affected group detaches once. On a different order the processor drops those entries and computes only requested misses.

An unchanged order allows a stronger shortcut. If nothing was invalidated the old answer survives. Otherwise the processor refreshes affected live keys and drops inactive ones. Small groups get a fresh trace per key. For at least eight keys all present in the frame, a group can instead share a fresh dictionary whose missing entries fetch current field values. The callbacks use its ordinary lookup method. Each distinct name reaches the underlying field table once per group, even with repeated reads.

The resulting dictionary keys form the union of the group's new dependencies. Install that union even if the outputs did not change. When it differs from the old signature, trace the members individually on the next invalidation to recover finer groups. The threshold of eight is a heuristic.

## Why reuse is exact

If no previously read field changes, determinism preserves each successive read and the final result. A union covers every member's reads, so extra dependencies can only cause extra work. A plain key or a watched key without reads needs no invalidation.

Equal final values preserve all positions. For ranking, a changed key is also harmless if its old and new values are both strictly below the previous kth score. The bulk check can use both group maxima. Otherwise the processor ranks again, keeping earlier positions first on ties. Equal items occupy separate positions. Published tuples are never patched.

## Costs and limits

For n positions, materialization takes O(n) expected dictionary work plus callbacks and tracing on misses. Ranking uses a maximum, a heap for small k or a stable sort, with O(n log n) worst-case sorting work. Comparing equal frame tuples can still scan n positions. An update pays for the replacements, affected reverse links, detached memberships and refreshed reads. Checking membership in a recurring view can require building a set once.

For capacity C and F fields the retained data uses O(C + F + D) logical entries, where D counts field links across distinct group signatures and is at most C times F. One order of length at most C survives. An overflow retains only a fitting current view or clears the table. Temporary values and indexes can grow with the frame.

The shared reader can transfer to any runtime with pure callbacks and named reads. Diverging branches may broaden a union even when its field set stays unchanged. Unique signatures, broad edits, frequent overflow and expensive transformations shared by many different keys can all reduce the benefit.
