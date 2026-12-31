# Weighted walks with uneven fan-in

When many states lead to one hub, the remaining walk can be shared. Each incoming path still owes its own departure costs. Sibling branches check whether a traversal accidentally keeps a previous branch’s state at the same depth. Other cases vary the entry position around a cycle, shuffle vertex numbers and combine positive and negative fixed points.

Two leaves reach a five-state cycle after exactly 3,001 transitions. Queries stop on either side of that boundary and one full lap later. The short spokes case needs only six transitions on a graph with 4,096 states, so building a full index could be wasteful.

Seven references detect a repeated state and multiply the signed gain per lap. The long rim uses a constant charge plus telescoping differences. The checker independently doubles weighted transitions and verifies every reply in order, including duplicates.
