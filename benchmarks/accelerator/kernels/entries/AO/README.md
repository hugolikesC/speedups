# One score per key, one ranked node per group of duplicates

A frame that fits in capacity can reuse its layout. At each replacement the stream checks the old field value and unions the subscribers of fields that actually changed. It installs all replacements before invoking callbacks. An unused update on an identical layout can return the previous tuple immediately.

Each cached source key subscribes once to every field its last calculation read. If those values stay fixed, deterministic evaluation follows the same branches by induction over successive reads. When a key does need evaluation, the stream replaces its subscriptions even if the final value stays equal. For example, switching between two equal readings can change which future edits matter. Changes to several dependencies of one key trigger one evaluation.

## Two ways to expand a key

For a full reply with unique keys, dictionary insertion order already gives position order. With duplicates, the layout assigns each key a dense slot and builds an operator.itemgetter projection of the slots in input order. A changed value updates one slot regardless of multiplicity. Only a changed final value requires a fresh tuple. This still copies one reference per position in native code.

For ranking, an indexed binary heap holds the first position of each key, ordered by negative final value and then position. The remaining occurrences of that key form an increasing linked list of positions. Every edge in this combined tree leads to a worse rank. Removing the best available node from a temporary priority queue and adding its children therefore emits exact positions in order. For a large prefix of unique keys the implementation sorts the heads directly.

A changed key repairs one heap path. Many changes trigger a single heap rebuild. If every changed head was and remains strictly worse than the previous kth pair, all its followers also lose and the old reply remains valid. The heap still receives those edits.

## Costs and limits

Let n count positions, u distinct keys, C capacity, F fields and D retained key to field subscriptions. The following costs assume ordinary hash behavior and fixed cost integer operations. Large integers and collisions can add work.

* On a retained layout, discovery costs one check per supplied field and one visit per affected subscription, plus tuple comparison. Identity is constant time. A fresh equal tuple may require n comparisons.
* Each affected key incurs its callback and read tracking costs, including comparison with the old read set. Post results are shared by exact raw input. On overflow the post table retains the most recently inserted half of capacity, rounded up. This occasionally copies O(C) entries and amortizes that work across insertions.
* For m changed final values, rank maintenance costs O(min(u, m log(u + 1))). A new ranked reply costs O(k log(k + 1)) or O(1) for k equal to one. A changed full reply costs O(n).
* Reordering or resizing requires another layout pass, plus removing discarded subscriptions. The first C distinct keys survive for the next frame. Oversized layouts retain no positions and rank directly by selection or stable sorting. Zero capacity keeps only the field state between frames.
* Persistent storage uses O(F + C + D) live entries with D at most F times C. Sparse sets can keep extra allocated space after deletions. Temporary work can include all n positions, u distinct keys and their post inputs. The caller owns saved tuples.

The transferable step is to give only the first occurrence a mutable rank entry and defer expanding duplicates until selection reaches them. This helps most when layouts persist and k is small. Frequent permutations, broad dependency changes and cheap callbacks can make bookkeeping more expensive than direct evaluation.

The checks compare complete replies with direct evaluation and an independent position sort. They include equal outputs across routing changes, preserved replies, ties, large integers and zero capacity.
