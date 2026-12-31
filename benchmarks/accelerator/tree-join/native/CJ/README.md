# Compact indexes for grouped tree joins

Process tables in reverse order. For each key requested by a parent, store the number of compatible subtree choices and the sum of their weight products. Given a row, its children are independent. Multiplying counts combines their choices. Distributivity gives the same rule for weighted sums, including the row weight. Add across rows with equal keys, keeping positive counts even when weights cancel.

A child keyed by the grouping column can join after aggregation. A single admissible key lets the parent discard other rows before sorting. Compact integer ranges use direct offsets. Sparse keys stay sorted separately from the totals. Sorting moves eight-byte pairs, with stack space for sixteen. Sparse searches may require binary search.

At twelve tables of 32,768 rows, key and total arrays reserve at most 13.5 MiB of payload. Exact arithmetic relies on counts and sums of absolute products staying within 2^120 at every step.
