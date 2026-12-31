# Sharing deterministic walks by starting state

Short requests run directly for at most 32 steps. Pending output slots link requests by start, preserving their original positions. A single start needs only the path to the longest request or the first repeat. Sparse batches try separate walks for at most one transition per sixteen graph states in total.

For remaining starts, follow unseen states until a walk closes a cycle or joins an earlier path. Reverse links expose the trees feeding each cycle. An iterative traversal stores the cycle followed by the active tree path, which together fit in one array of state numbers.

A second array holds signed cost prefixes. Two entries give the cost of a walk ending inside the tree. Longer walks pay for the tail, whole laps and a partial lap. Subtracting the cycle entry prefix accounts for starting partway around.

Expected time and space are linear in states plus queries. Sparse attempts can repeat work, and the shared traversal allocates whole-graph arrays even when few states matter.
