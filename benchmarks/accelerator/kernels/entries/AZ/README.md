# Incremental replies from shared position lists

`make(score, post, initial, k, capacity)` builds a private stream. Each call to `apply(items, changes)` returns an immutable tuple. The same loop handles plain and watched scores with either full output or ranked positions.

## Invalidation and placement

The table stores the final value once per key. A separate bounded LRU cache shares transformations across equal raw scores. Every distinct field read creates a reverse edge to the key. Actual changes invalidate the union of their readers and remove those keys' old edges. All replacements take effect before scoring. A surviving key saw exactly the same replies to every previous read, so determinism preserves its branches. A recomputed key records fresh edges even if the final value stays equal.

An identical layout with no invalidated keys reuses the answer. When all cached keys are active, changes with equal final outputs or changes strictly below the ranking cutoff can also avoid constructing an index. The first update that needs fan-out groups positions by key in ascending order. Full replies patch a private list at the changed keys' positions and any replaced slots. A contiguous run can be assigned in one slice. Publishing a changed list as a tuple preserves older replies.

Equal-length layouts of at least 128 positions use comparisons of 64-item slices to find up to 12 substitutions. Only differing slices need a position loop. More edits, a resize or a short changed layout trigger a fresh map and, if needed, stable selection by position. These thresholds are heuristics.

## Ranked duplicates

Keep one representative per key ordered by decreasing final value and increasing first position. Every later occurrence follows its representative. Any key beyond the first k representatives already has k positions ahead of it. A heap therefore needs at most those k lists to emit the exact winners, advancing only the list just selected. Sparse changes update the sorted representatives by binary search. If all affected groups stay behind the previous last winner, the reply survives. Moving a later duplicate can affect winners even when its representative stays fixed, so edits check both groups against the cutoff.

This prefix bound transfers to any ranking where every occurrence shares its key's priority and position breaks ties. A key repeated a thousand times still needs just one index entry for its ranking priority.

## Costs and limits

For n positions and u active keys, tuple comparisons and edit discovery can still cost O(n). Initial grouping and copying a changed full reply also cost O(n). Invalidation visits the supplied changes, affected reader sets and removed edges. New evaluations pay for their actual reads. Warm full updates visit the edited slots and the changed keys' occurrences. Cache trimming can scan all retained keys.

Binary search takes O(log u) comparisons but each list update can shift O(u) references, or O(n) inside a duplicate list. Broad ranking updates rebuild in O(u log u). Merging takes O(k log(k+1)). Fresh ranking can cost O(n log n). Rapid reorders, wide dependencies and cheap callbacks can make rebuilding or maintaining indexes costly.

With capacity c and f fields, retained storage is O(c + f + e) logical entries for e distinct cached read edges, at most c times f. Allocated sets can retain spare space. Oversize frames retain no layout. If distinct keys also exceed capacity, a temporary table handles new keys within that frame. Zero capacity keeps only field state between calls. Costs assume ordinary hashing and unit-cost integers.

`check.py` compares complete frames to direct evaluation and independent sorting, checks capacity and index invariants, and rechecks saved replies and inputs.
