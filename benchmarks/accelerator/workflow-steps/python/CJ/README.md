# Weighted walks through merging paths

The solver writes replies into their original slots. Short walks run directly. A lone request uses doubling blocks to detect a repeated state in constant space. In batches, sparse walks share a budget of n steps.

For longer walks, each newly discovered path occupies a contiguous block with prefix sums. It either closes a cycle or joins an earlier block. Each block records its remaining distance and signed cost to a common point on the cycle. Subtracting two costs to that point gives the exact cost between them. Beyond it, integer division counts complete laps and a prefix difference prices the remainder.

One skip link per block combines two equal spans and one edge. These spans form a skew binary representation, permitting logarithmic ancestor lookup. Only walks ending inside an earlier block need that search.

For n states and q queries, worst-case work is O(n + q log(n + 1)) and storage is O(n + q). Indexing can visit a long suffix beyond a requested endpoint.
