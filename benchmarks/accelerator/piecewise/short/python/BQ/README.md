# Forward differences for short cost schedules

For a quadratic starting at c, the first change is a + b. Each subsequent
change adds 2a. Two nested accumulators stream the exact predicate values
using integer additions. A linear predicate uses a range. For two fixed
charges at the root, counting true comparisons suffices.

The interpreter visits each needed expression occurrence once. Constants
stay scalar until combined with a varying stream. A uniform decision skips
the unused branch. Mixed decisions use one byte per index and combine both
streams in order.

Inputs must be valid trees with zero through sixteen indices. Mixed decisions
can compute discarded values, especially in nested branches. Iterator setup
can outweigh the saved traversal on very small expressions.
