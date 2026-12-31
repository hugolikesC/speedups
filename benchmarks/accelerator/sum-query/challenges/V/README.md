# Sums along four linked tables

Each chain selects one row from each table. Every adjacent pair must pass
its comparison. The answer adds one integer per complete chain, counting
duplicate rows separately.

The ties case counts paths through repeated keys. Stairs sums endpoint
distances across nondecreasing paths. Turns uses strict comparisons at
alternating peaks and valleys. Exclusions tests three unequal pairs.
Vacant has an empty interior table. Split has matches on every edge but
no complete path. Both sums are zero.

Wide squares a signed factor and exceeds 64 bits. Expansion has 64 terms
before cancellation and 2,048 possible row combinations before filtering.
