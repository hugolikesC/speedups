# Exact sums over a tree of comparisons

Solve expands at most 64 products and combines like terms. Fields constrained to be equal can share a variable. Evaluating each row’s factors together preserves correlations and duplicate rows.

For a fixed parent row, its child branches vary independently. Multiplying their subtotals therefore sums every combination. A branch omitted from a product supplies its matching count. Unrestricted edges split the tree into independent components. Constant endpoints turn comparisons into local filters.

Equality uses buckets for shared keys. Excluding equal keys requires subtracting the matching bucket from the total. Ordered comparisons sort the smaller side and accumulate only requested prefixes.

For N rows, index construction costs O(N log N) with expected constant-time hash operations. Each product needs O(N) arithmetic operations under the field and degree limits. Each branch stores counts on demand and one recent weighted result, keeping storage linear. Changing products can force rescans. Individual integers promote to arbitrary precision on overflow, so operation costs depend on bit length.
