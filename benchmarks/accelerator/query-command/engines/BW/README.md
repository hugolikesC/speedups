# Checked sums over joined tables

`Try` distributes the expression into at most 64 monomials, identifies columns equated by joins and combines like terms. Each local product uses fields from one physical row, preserving correlations and duplicate multiplicities.

Each filtered edge indexes the smaller table. Equality uses integer buckets. Exclusions subtract one bucket from the total, or select the sole alternative directly. Ordered comparisons sort keys once and locate strict or inclusive boundaries by binary search. Prefix sums then supply matching totals.

For two filtered tables, a single monomial needs just a parent scan after child aggregation. Multiple terms share bucket vectors until their last dot product. Larger trees send sums from children to parents and reuse unchanged subtrees. Independent components multiply their totals. Each vector holds at most one more entry than the smaller table has rows.

Successful results are exact. An overflowing signed 64-bit intermediate requests fallback from the caller even when later cancellation could help. Sorting and indexing may dominate short queries.
