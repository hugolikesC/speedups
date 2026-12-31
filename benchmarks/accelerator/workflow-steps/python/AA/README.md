# Charging for walks along shared routes

Short walks run directly. Sparse batches first try bounded walks with checkpoints at doubling intervals. Returning to a checkpoint proves a complete lap and gives its signed cost. Multiplying that cost skips further laps exactly.

For unresolved requests, follow each new path until it merges or closes a cycle. Omit the closing edge of each cycle. Child and sibling arrays represent the resulting trees in reverse. Pending answer slots link requests starting at the same state.

An iterative traversal tracks the charge to the root. A walk ending before the omitted edge reaches an ancestor. Subtracting its charge gives the exact cost. Longer walks add complete laps and one cycle prefix to the charge for reaching the root. When all remaining walks take at least n steps, no ancestor history is needed.

Total time and space are O(n + m) for n states and m queries. Failed probes repeat work, and initializing arrays can dominate when few states matter.
