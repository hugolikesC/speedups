# Weighted walks with one shortcut per path

Short requests run directly. A single request can detect a cycle with doubling windows and constant storage. In a batch of m requests on n states, an unindexed walk of at most n divided by m steps can use the same method. These probes together visit at most n edges.

Longer requests index unseen states until a state repeats. A path stores its cycle entry, period and total cost per turn. A prefix sum measures any interval within the path. When paths merge, a correction aligns their prefix sums at the join. Whole turns add an exact signed multiple of the cycle cost.

Walks ending across several joins before the cycle use skew binary jumps. Merging equal spans keeps the lookup logarithmic. Expected time is O(n + m log(n + 1)) with O(n) working storage plus answers. Indexing a long tail for a request that ends near its start can waste work.
