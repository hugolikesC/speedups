# Grouped tree joins with adaptive key storage

Process tables in reverse order. Each child reports a count and a signed sum of weight products per join key. For a fixed parent row, child choices are independent. Multiply their counts together and their sums by one another and the row weight. Add both results into the outgoing key. A zero count means absence. A zero sum can reflect cancellation.

An inclusive span of at most twice the row count and at most 65,536 keys gets a dense array. Wider spans use a hash map reserved by row count. Dense arrays cost at most 2 MiB each. Sparse root labels need sorting. Child indexes expire after their parent consumes them.

When the dense span covers at most half as many slots as rows, apply children keyed by the outgoing column once per occupied slot. Their factors are constant within that slot. Exact arithmetic assumes the stated 2^120 bound on counts and absolute product sums.
