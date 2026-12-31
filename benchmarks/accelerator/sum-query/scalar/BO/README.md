# Scalar sums over joined rows

The grouped D implementation prepares labels, counts and totals. This version
sums directly at the largest table in each connected component. Reversing an
edge also reverses its comparison. A single surviving product needs no plan
for sharing intermediate columns.

Single-row tables turn comparisons into filters. Fields linked by equality share
a symbol, so identical products can cancel early. Independent tables contribute
sums of local products, using their row counts for absent factors. Multiplying
fields within each row preserves correlations and duplicate rows.

Given one parent row, its child subtrees are independent. Each child groups
contributions by key. Equality uses lookup. Other comparisons use subtraction
or ordered cumulative sums with strict or inclusive cuts. When several terms have
identical outside factors and small child key sets, their single-use contributions
can be combined before looking up parent rows. Shared columns are materialized
and single-use columns stream.

Planning may cost more than it saves on tiny tables. Wide expressions can
require another pass over rows, and many distinct inequality keys increase
sorting costs.
