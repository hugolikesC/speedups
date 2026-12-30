# Rank with a deferred second key

Each sort key pairs a primary value with a small object holding the row. Tuple comparison reaches that object only when primary values match. It computes each secondary value once on demand and saves it for later comparisons. Equal secondary values leave neither row smaller, so stable sorting preserves their order.

For a partial result, the last row of the retained prefix sets a cutoff. Any later row tying or trailing it already has enough predecessors to exclude it. Better candidates join the prefix until the pool doubles. A stable sort then restores the best prefix, reusing the saved values.

The extra objects cost memory. Frequent ties with cheap callbacks add Python comparisons, and descending inputs can force repeated sorting.
