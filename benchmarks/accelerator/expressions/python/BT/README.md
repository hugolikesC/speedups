# Folding sums at each branch of a join

The planner substitutes equal join fields and collects polynomial terms. Six bits per exponent suffice for 48 leaves. After processing a table, its exponent slots identify the sums supplied to its parent.

Terms with the same factors outside a subtree share one local sum. Proportional sums share a column. If fewer distinct products suffice, send those products separately. When additive terms share a child multiplier, add them before multiplying. Unrestricted edges and fully verified constant results permit scalar substitution.

Each child supplies a count even for terms that omit its fields. Equality uses a dictionary. Inequality excludes the equal bucket from the total. Ordered comparisons use sorted prefix or suffix sums, with one binary search per parent row shared across columns.

For a fixed parent row, sibling choices are independent. Multiplying their contributions and summing over physical rows therefore preserves duplicates and correlations within each row. Only counts determine which root groups survive cancellation.

With N input rows and T distributed terms, the fixed table limit gives expected O(NT + N log N) execution after planning and O(NT) space, counting integer operations at unit cost. Tiny inputs can pay more for planning than evaluation. Many distinct keys, weak factor sharing and large integer powers increase costs.
