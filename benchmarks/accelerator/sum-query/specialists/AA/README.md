# Pricing every trail trip with three scans

This specialist accepts the fixed unfiltered comprehension over `jobs`, `crews` and `kits`. Let J, C and K denote their row counts. Every physical row participates independently, including duplicates. An empty table gives zero combinations.

Sum the four job columns and double the first for the return journey. Call these totals D for round-trip distance, A for ascent, N for drains and R for road charges. Each crew’s rate is the sum of its last two fields. Accumulate W for total rates, P for rates times walking pace and H for rates times climbing time. The products must use values from the same crew.

The kit columns sum to preparation time T, clearing time F, carrying time L and supply cost S. Distributing the invoice across independent choices gives the exact total in cents

`K × (D × P + A × H + C × R) + W × (J × T + N × F + D × L) + C × N × S`

The calculation takes O(J + C + K) integer operations and a fixed number of accumulators.
