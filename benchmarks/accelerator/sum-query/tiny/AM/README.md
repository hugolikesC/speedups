# Cold scalar sums for small tables

The solver accepts up to 128 rows per table and 4,096 choices before filtering. A single table streams columns through integer operations. Comparisons with fixed rows become filters when at most two tables vary.

For two varying tables, a product of separate expressions can use grouped sums or sorted prefix sums. Addition and subtraction weight each side by its match count. Independent choices factor directly. Comparisons covering at most 32 pairs use a scan to limit setup. Mixed expressions keep qualifying rows aligned.

Larger trees prune failing prefixes and reuse matching rows by parent key within the call. Only referenced columns need expansion. Dense matches can still require space proportional to the number of selections. For very short jobs even inspecting the expression can outweigh direct iteration.
