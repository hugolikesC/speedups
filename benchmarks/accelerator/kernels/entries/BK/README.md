# Repairing a repeated scan by key

`make(score, post, initial, k, capacity)` creates a private online processor. Call `apply(items, changes)` once per frame. It returns the final values in input order when k is absent, or the k best positions by decreasing final value and increasing position. Plain and watched scores use the same layout and ranking code.

## One protected prefix

Let C be capacity. The processor keeps the first min(C, n) positions of one n-item scan. It checks the exact tuple on each request. A single different request uses the cache without replacing the layout. A second consecutive mismatch installs a new prefix. This keeps A available during A, B, A, B and also lets the processor adapt when requests change. Empty requests apply replacements and keep the layout.

On installation the processor admits the first C distinct keys, which cover every prefix position. Source evictions wait until the whole batch has used the old entries. New post results are staged separately and admitted after the scan, using FIFO replacement. This avoids evicting a later hit to admit an early miss in the same frame. With zero capacity only field values carry over.

A matching scan just over capacity processes its suffix separately. For maps the two tuples concatenate. For ranking, any omitted prefix position already has k better prefix positions. Ranking the saved winners followed by the suffix is therefore exact, including ties. A suffix whose maximum ties or falls below a full prefix's kth value cannot displace a winner.

## Local changes

Each retained watched key subscribes to the distinct fields it actually read. Until one changes, deterministic execution follows the same reads and produces the same result. Changed fields invalidate their subscribers before any evaluation. Recalculation replaces the subscription set even when the final value stays equal.

Two sets distinguish invalid source values from outstanding layout repairs. For example, B may refresh a shared key after an edit. Its source value is then valid, but the saved A reply still needs to see that edit. Conversely an invalid key outside A can remain stale after A is repaired. This separation transfers directly to a runtime with several materialized views.

On first repair the prefix builds a list of ascending positions per key. Maps scatter only changed final values to those lists and copy the result to a tuple when necessary. Earlier answers never alias mutable buffers.

## Ranking repeated keys

A group's first position is its strongest candidate. Compare both its old and new value at that position with the previous kth value and position. If every edited group loses both comparisons strictly, all winners and their ordering survive.

When a new ranking is needed, a heap holds the best position of each group. An edit pushes one replacement head regardless of multiplicity. A private record reference distinguishes obsolete entries even after a score returns to an earlier value. The heap is discarded before exceeding two entries per distinct key on average and rebuilt on demand.

A second, temporary heap contains the next positions of groups already opened. At each step the better live head across the two heaps is the best remaining position. Advancing only that group preserves this invariant. The processor restores the extracted live group heads for future frames.

## Cost and limits

For prefix length P, U distinct prefix keys and F fields, retained storage is O(C + F) plus subscriptions in both directions, at most O(CF) links. The post cache holds at most C raw inputs. Temporary batch storage can grow with n. These bounds count entries. Integer arithmetic, hashing and equality also depend on operand size.

Exact tuple comparison and slicing can traverse P references. After the first O(P) indexing pass, repairs visit affected subscribers, refreshed reads and changed groups. A changed map writes the affected positions and still copies P references for an immutable result. Building the rank heap costs O(U). Individual head changes cost O(log(U + 1)) amortized. Extracting h prefix winners costs O((h + z) log(U + 1)) for z obsolete heads discarded, each charged once to a prior edit. A fresh ranking uses a bounded heap for small k or a stable sort otherwise.

Changing layouts, long suffixes, broad invalidations and large k can make maintenance more expensive than a fresh calculation. In alternating scans only one layout gets incremental repairs. The other still needs an ordered gather and possibly a ranking.

`check.py` compares full results with direct scoring and sorted indices, checks earlier snapshots and cache bounds, and exercises capacity edges, intervening scans, branching reads, repeated ties and large integers.
