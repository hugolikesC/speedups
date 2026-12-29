# Split where repetition changes

Fewer than 32 items go straight through both maps. For larger batches,
each stage checks for constant keys and identical halves. It samples
the edges and spaced positions without calling either function. If repeats
appear confined to one half, the method examines that half again.
A long unique prefix can therefore avoid indexing when the tail repeats.

A proposed table must eliminate at least a quarter of the entries.
Dictionary insertion order aligns computed results with distinct keys.
Looking up every position restores the original order. The same decisions
apply to prepared values, so different records can share a label.

Only one half recurses per split. Extra work and storage are linear
under ordinary hashing. A counterexample is a long unique middle between
two short constant runs. Both samples can suggest reuse, then the full
table gets built and discarded. Direct mapping avoids that cost.
