# Parentheses in conditional schedule totals

These eight expressions test whether a reader preserves the arithmetic tree before computing a total. Parentheses determine the grouping of subtraction, products and nested alternatives. The final example mixes explicit grouping with ordinary precedence. Negative decimal literals occupy single leaves, including after a subtraction sign. An empty range still requires both branches and every multiplication by zero.

The closing comparison has consecutive roots at the last included index and the excluded endpoint. Its large terms cancel exactly. Separate cases reach depth 24 through right-nested differences, 95 nodes through balanced blocks and degree eight through repeated products.

Expected tuples follow the grouping by hand. The checker compares each node with Python syntax data, then checks sampled values using factored comparisons and simplified formulas. Endpoint probes never require walking the full range.
