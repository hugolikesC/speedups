# Weighted walks with a flattened reverse forest

Short walks and cycles of length one or two need no index. Repeated starts share a recorded orbit. For sparse batches, bounded exploration can answer long requests on small cycles without allocating arrays for every state.

For remaining queries, follow successors until reaching a new cycle or a previously visited state. Reverse each new tail and splice it immediately after its attachment point. This inserts a first child in depth-first order. The traversal therefore keeps every ancestor on the current path, even when branches merge. No recursion is needed.

A walk ending on the tail subtracts two path sums. A longer walk adds the tail cost, whole cycle costs and a signed prefix difference. Query indices restore input order and duplicates.

For n states and q queries, expected time and space are O(n + q). Sparse exploration can repeat work before fallback. The forest allocates state arrays even when some components remain untouched.
