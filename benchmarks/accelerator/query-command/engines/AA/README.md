# Sharing comparison indexes across exact sums

Expand the expression into signed products and combine equal products. A product has at most 48 factors, so six bits per field exponent suffice. Each comparison gets one index for the entire query. Equality selects a bucket. Inequality by exclusion subtracts that bucket from the total. Ordered comparisons use sorted keys and cumulative sums, reversing both sides when necessary.

For each row, multiply its field powers by the qualifying subtotal from each child. The children are independent given that row. Missing factors contribute counts, preserving duplicate selections. Independent trees contribute scalar factors.

Products share a subtree result when their local exponents and child requests agree. The last consumer releases the cached vector. Checked signed arithmetic promotes overflowing operations to fresh arbitrary-precision integers. Cancellation can restore the narrow representation.

With N rows and S products, expected setup costs O(N log(N+1)). Evaluation uses O(NS) row visits. Many live vectors can take O(NS) space, and wide products increase arithmetic costs.
