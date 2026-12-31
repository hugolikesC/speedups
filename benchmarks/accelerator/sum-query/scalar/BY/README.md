# Scalar sums over related tables

The grouped solver builds label totals and counts for every output group. This version sums each surviving term directly, applies its coefficient once and requests counts only where a term needs multiplicity. Six bits per field encode exponents. Even the largest expression has at most 48 leaves, so adding exponent codes cannot carry across fields.

A fixed child filters its parent. Independent components are processed in increasing order of input rows. Summing one component replaces each distinct product of its fields with an integer. Terms that now agree elsewhere combine. Complete cancellation can avoid sorting the next component.

Within a component, each physical row multiplies its own fields and the sums from its children. This preserves correlations because sibling choices are independent given that row. Equality uses sums by key, exclusion subtracts matching sums, and ordered comparisons use sorted prefixes. Repeated subtree requests share results within the call.

Tiny joins can lose to planning overhead. Many distinct products require repeated scans, and large powers increase integer costs.
