# Weighted walks with deferred path storage

Short requests run directly. For a few long walks, a marker moves at doubling intervals. Returning to it reveals a complete lap and its signed cost. Requests sharing a start can reuse one path prefix when their combined search fits the state budget.

Larger batches link requests by start using unfinished output slots. Following successors from those starts either discovers a cycle or joins an earlier path. Cutting each closing edge produces a forest. Incoming links use flat arrays, with sibling storage allocated only at the first fork.

Cycle prefix sums give the cost of partial laps. Traversing incoming branches tracks depth and cost to the cycle. Only a request ending inside a branch needs its path. The first such request reconstructs that stack, and the traversal maintains it thereafter.

Each tree needs at most one reconstruction. Work and storage are O(n + m) for n states and m requests. Initializing arrays can dominate when few states are reached.
