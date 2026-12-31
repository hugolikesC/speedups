# Partial blocks and one extra key

A batch index can lose the final row when it summarizes only complete blocks. Padding a partial block with zero keys can also create false matches. Eight cases use odd lengths and reserve key zero for the last row. Its weight is −2,147,483,648. Searching for zero over the full input must find exactly one row. Removing that row leaves no matches.

The larger cases vary the spacing of repeated keys. After ten initial probes, each group of five requests splits one rectangle twice, first by position and then by key. Both splits must preserve the count and weight sum. Tiny cases isolate ties, reversed bounds and signed extremes. The largest signed key can never match because the upper bound is exclusive.
