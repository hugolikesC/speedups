# Summing costs between exact integer boundaries

The solver represents each branch by polynomial coefficients on consecutive index ranges. A strict negative test becomes a nonpositive test after adding one. Exchanging the branches handles complements. With a positive quadratic coefficient a, multiplying the polynomial by 4a gives the square of 2ax + b minus the discriminant. An integer square root therefore bounds the accepted interval exactly. Equality also requires a perfect square and divisibility at each root. Linear and constant tests use separate rules.

The solver visits only selected branches. Binary arithmetic merges their ordered boundaries and combines coefficients on each overlap. Factored power sums through degree eight give prefix totals. Their first differences are the corresponding powers, so subtracting endpoint totals counts precisely the requested indices.

With N nodes, K final or intermediate intervals and degree d, a conservative operation bound is O(NK(d+1)²). Numerous isolated roots can fragment the work. Large coefficients increase integer arithmetic costs.
