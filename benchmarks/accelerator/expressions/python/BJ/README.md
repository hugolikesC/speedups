# Sharing comparison boundaries across terms

For an inequality, sort the smaller distinct key set. When indexing parent thresholds, place each child in the first bucket that accepts it. For parent ≥ child, this is the first threshold at least as large as the child. Strict comparison moves past ties. Reverse the order for parent ≤ child. Prefix sums then answer every parent. When indexing children instead, each distinct parent gets the length of its accepted prefix. Duplicate keys share these positions. If every parent accepts the same subset, filter the child once before planning its descendants.

Equality groups matching keys. For `!=`, subtract the equal-key sum from the total. Independent choices need only a total.

Expand the expression, collecting equal monomials. Six bits per exponent suffice for 48 leaves. Within a row, multiply its column powers and the sums from its children. This is exact because child choices are independent once the row is fixed. Cache subtree sums requested by multiple parent terms. Evaluating the constant one separately preserves counts even when signed totals cancel.

For N rows across the bounded tree and T distributed terms, expected work is O(N log N + (T + 1)N) with unit-cost arithmetic. Space is O((T + 1)N). Distinct keys and many unrelated terms reduce reuse. Large integers increase arithmetic costs.
