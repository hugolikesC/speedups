# Weighted walks through shared paths

A single request uses doubling windows. Returning to the window’s starting state reveals the cycle length and cost, so division skips complete turns. For m requests on n states, walks of at most max(4, n // m) steps can run directly within a linear budget.

Long walks append unseen states until they meet a recorded state. Prefix differences give costs within each segment. If the first segment covers every state, one array lookup locates each start. Otherwise each joining segment translates the older segment’s cost and position origins to agree at the join.

The physical cycle entry stays separate from the arithmetic origin. Joining midway around a cycle can move that origin back onto the tail. Only after entry can division select complete turns and a remainder.

For walks crossing multiple segments before entry, an iterative reverse traversal finds endpoints on a path stack. Time and space are O(n + m). Indexing can allocate n slots for very few reachable states.
