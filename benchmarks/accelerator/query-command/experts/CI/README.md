# Total positive heading gaps

For each page count x and peer count y, add x minus y only when x exceeds y. Every physical record counts. Up to 64 pairs are checked directly. Otherwise index the shorter table, swapping and negating both inputs when necessary to preserve the signed difference.

For compact heading ranges, each unit increase in x adds one per peer at or below the old x. This recurrence converts frequencies into gap totals. When the heading sequences agree element by element, count pairs crossing each unit boundary directly. Wide ranges use sorted keys and prefix sums.

For N total rows and m indexed rows, the histogram takes O(N) time and sorting takes O(N log(m+1)). Both use O(m) extra space.

At most 2²⁸ gaps contribute up to 2,000,000 each. Their sum stays below 2⁴⁹. Prefix sums and individual lookup calculations stay below 2³⁵ in magnitude. Signed 64-bit arithmetic is exact before conversion to a fresh big integer.
