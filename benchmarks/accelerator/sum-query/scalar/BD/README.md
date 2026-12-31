# Scalar sums over related tables

The grouped planner builds a count and a total for each root key. This version sums weighted products directly, avoiding root buckets and sorting. With at most one varying table, it filters rows and evaluates the original arithmetic without expanding products.

Equality identifies interchangeable columns. Six bits per exponent cover all 48 possible leaves. Collecting signed products removes cancellations. Independent components contribute scalar factors. A subtree computes only requested products, including a count when a term omits that subtree. A zero subtotal removes only the terms using it.

Children are independent given a parent row. Multiplying their subtotals is therefore exact. Local factors stay paired on their original row. One equality sum uses a dictionary. Ordered comparisons share prefix or suffix boundaries. A uniform parent key needs just one filter.

For bounded formulas, work is expected linear in input rows plus sorting and binary searches. Distinct products can require many intermediate columns. Setup can dominate small joins, and large integer products increase arithmetic costs.
