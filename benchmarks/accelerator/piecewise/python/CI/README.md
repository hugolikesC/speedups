# Exact totals over integer intervals

Linearity lets the solver add independent totals, subtract them or apply a constant multiplier without merging their boundaries. Within a product, each factor supplies polynomial pieces in order. Advancing both lists to the next endpoint preserves every overlap. A repeated factor can reuse its pieces within the call.

Integer comparisons reduce to equality or a nonpositive polynomial. Strict negativity means adding one before testing. A negative leading coefficient can be reversed by complementing the condition. For positive quadratic coefficient a, a nonpositive value requires (2ax + b)² ≤ b² − 4ac. An integer square root therefore gives exact inclusive bounds. Equality also requires divisibility, which isolates single slots.

Closed power sums through degree eight total each piece. With N nodes, K intervals and degree d, polynomial work costs at most O(N K (d+1)²) arithmetic operations. Dense products and many overlapping boundaries cost more. On very short ranges, a literal calculation may be cheaper.
