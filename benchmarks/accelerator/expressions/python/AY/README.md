# Reusing join decisions across polynomial terms

Expand the expression and collect like terms. One byte records each field’s exponent. With at most 48 leaves, adding exponent patterns cannot carry between fields. Keep a separate constant product for counting, so cancellation never removes a valid group.

For one product, multiply fields from the same physical row before summing. Given that row, child choices are independent. Multiply their conditional sums and the local product. Send the result to the parent by summing over eligible rows. At the root, apply coefficients and group by label. Cache local powers and subtree results only when their patterns recur within the call.

Each edge gets one plan. Equality uses representative row positions and folds duplicates into them. With at most one distinct key per four rows, it sums whole buckets instead. Inequality can subtract equal matches from the total. Ordered comparisons use inclusive or exclusive prefix boundaries, reversing for suffixes. When parent thresholds are scarce, sort those thresholds and bucket children between them. Unrestricted edges need one sum per pattern.

Let N count rows plus parent rows per edge, L count expression nodes and T count distributed terms plus one. Expected work is O(N log N + T(N + L)) with ordinary hashing and unit-cost integers. Space is O(TN). Many distinct terms increase vector storage. For tiny jobs planning may dominate.
