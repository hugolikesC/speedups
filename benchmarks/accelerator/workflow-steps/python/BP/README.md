# Reusing paths that merge

Short walks use a bounded direct loop. Longer walks append unseen states to a flat array with prefix sums. Each run ends at a cycle or joins an older run. Sparse batches can start with a dictionary and switch once to a dense index.

Subtracting a run’s delay from a slot and its credit from the prefix sum aligns both values at the join. These coordinates then advance by one step and its signed cost. Whole laps use integer division and the cycle sum. Prefix differences give the balance, excluding the destination.

Earlier stops may need an ancestor run. Each run gets one jump. Combining two equal spans with one new link produces spans of 1, 3, 7 and so on. Jump lengths increase except for a possible first tie. A partial span splits into two smaller spans.

For n states, q queries and r ancestor searches, work is O(n + q + r log(n+1)) with O(n + q) space. Scattered starts can create many short runs.
