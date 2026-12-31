# Sharing products within each table

Distribute the expression and combine equal monomials. A binary tree with 127 nodes has at most 64 leaves, so seven bits per field exponent suffice. Adding packed keys multiplies monomials without carrying into adjacent exponents.

For each table, collect the distinct products needed from one row. Put frequent fields first and build a trie. For example, both x²y and x²z can use one vector of x² values. Compress paths without branches or requested intermediate results. Stream single products directly and process shared products in batches of 2,048 rows to limit temporary storage.

Sum each product across aligned rows, preserving correlations and duplicates. Distributivity permits multiplying these sums across independent tables. The empty product contributes the table length. After each table, combine terms whose remaining factors agree.

Expansion can create 256 terms. Trie construction and temporary vectors can cost more than direct multiplication when few prefixes recur. The field order is heuristic.

Run `python3 -IBS -bb check.py`.
