# Checked sums over a tree of tables

Try expands the expression into at most 64 products. It treats fields joined by equality as interchangeable and combines like terms. Within each table it groups rows by the fields still used, preserving multiplicity. It skips grouping for small tables and stops early when most sampled keys differ.

The planner removes rows without matching children, then removes rows unreachable from their parents. Equality uses key buckets. Exclusion subtracts a bucket from the total. Ordered comparisons sort distinct values on the smaller side. When that side is the parent, child values between successive cutoffs share a bucket. Prefix or suffix sums answer every cutoff.

Each product combines fields from the same row before multiplying by child sums. Each subtree can reuse its counts and its latest weighted sums. Storage grows linearly with input rows. Many distinct products can require repeated scans.

Try checks signed 64-bit arithmetic and requests exact fallback on overflow. Intermediate totals can overflow even when later cancellation would give a representable answer.
