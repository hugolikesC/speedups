# Summing products over independent rows

A bit mask records the tables each expression needs. Single-row tables supply constants. Addition and subtraction distribute through summation. Products with disjoint table sets factor into separate sums. Each unused table contributes its row count, even when its columns disappear from only one branch.

For overlapping products, group factors connected by shared tables. A group spanning several tables must contain an addition or subtraction involving several tables once products are flattened. Split that factor and recompute the groups. The binomial theorem reduces k identical mixed factors to k plus one branches.

Within a table, multiply on the same physical row before summing. Dedicated loops handle small column products and pairs of sums or differences. Larger expressions stream through aligned iterators. The cache stores scalar sums for this call, avoiding arrays of intermediate row values.

Different local products can still require separate scans. Many unrelated mixed sums can require full distribution, and planning can dominate tiny inputs.
