# Scalar polynomial sums over a join forest

The grouped AN solver builds root buckets, sorts labels and requests a count alongside every sum. This version reduces each independent tree directly to scalars. It computes a count only when an expression term needs the multiplicity of a subtree. Equality lets both joined fields share one exponent, so terms can cancel before reading any rows.

Each monomial multiplies fields within the same physical row. Given that row, choices in different child branches are independent. Equality uses buckets, disequality subtracts the equal bucket from the total, and ordered comparisons use sorted prefixes. Common factors across terms are multiplied once per row. Reused child vectors live until their last consumer. A signed subtotal of zero across different keys cannot justify dropping individual rows.

Independent trees are eliminated separately, starting with isolated tables. Combining terms after each elimination can leave just one product. Dropping the preliminary feasibility pass can waste work on selective joins. Many distinct powers increase the cost of vector storage and large integer multiplication.
