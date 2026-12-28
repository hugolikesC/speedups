# Stable top-k with a bounded reserve

The stream maps each distinct source key to its final integer value. A second cache maps raw scores to projected values. Full replies expand the results in request order. Ranked replies use positions, so two appearances of the same key can both win.

## Exact updates

A watched evaluation records the set of fields it read. If none changed, determinism gives the same first read and, inductively, the same choices and result. A changed dependency triggers evaluation against the fully updated field map. This replaces the read set even when the final value stays equal. Only a change in the final value needs to propagate to ranking.

A rewrite groups keys from scratch and checks any reusable previous entries. Smaller edits update the position index and the field-to-key index, each built only on demand. Moves finish before absent keys are evicted, preserving both sides of a swap. On a retained frame, identical items with no effective replacements reuse the immutable reply directly.

## Ranking invariant

Order positions by the pair `(-final_value, position)`, smallest first. Fresh selection uses a maximum, a stable heap selection or a stable sort. Initially the last winner defines a cutoff. With the whole frame selected the cutoff is unbounded. The maintained prefix contains exactly the pairs at or before that boundary.

For a sparse update, remove each qualifying old pair and insert each qualifying new one by binary search. The boundary stays fixed throughout the batch, even if its original position moves. Unchanged outsiders remain below it. An edit from one losing value to another outside the prefix only updates the value array. The sorted pair list can stay unbuilt until an edit touches the prefix.

If at least k pairs remain, their first k are the exact winners. Surplus pairs provide replacements for later demotions. Retain at most k plus a reserve of one quarter of k rounded down and clamped to 4 through 32. When trimming, tighten the boundary to the last retained pair. If fewer than k survive, select again from all current values and include the reserve. This defers extra selection work until the first failed cutoff check.

## Costs and limits

For n positions, the sparse edit limit is n divided by 12 rounded down and clamped to 1 through 32. A length change or too many item differences starts a rewrite. Excessive fan-out from changed values also triggers fresh selection. An equal-length comparison may inspect all n positions. The difference scan stops after the first excess edit.

With ordinary hash costs, rewriting takes linear grouping and gathering work plus dependency checks and missing callback evaluations. Building the two reverse indexes costs O(n) and O(d) for d recorded field reads counted once per key and field. Subsequent field edits visit the affected subscriptions. A changed full reply costs O(n) to gather. Selecting m positions costs O(n) for m equal to one, O(n log m) with the heap or O(n log n) with sorting. Each binary insertion or deletion may shift O(k + 32) entries. Constructing a changed ranked reply costs O(k).

For capacity C, the stream retains at most C keys and C raw scores, and keeps an ordered frame only when its length fits and C is positive. Oversized frames retain the first C distinct keys. Zero capacity keeps only fields and configuration. Live storage is O(F + C + d) entries for F fields, with d at most C times F. A rewrite can temporarily add O(n) entries plus the new dependency sets. Integer sizes and container allocation also affect memory.

The transferable shortcut is to forward changed projected positions to a cutoff test and pay for reserve winners only after a shortfall. Frequent demotions can still exhaust the reserve. Heavy duplication can turn a single key edit into a dense update. Short streams may never amortize indexing, and the thresholds are heuristics.
