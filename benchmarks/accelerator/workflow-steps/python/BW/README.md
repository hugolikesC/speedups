# Sharing weighted walks on first use

A step charges its starting state. Short requests walk directly, with an allowance that grows as queries become sparse. Isolated longer walks compare against the start of successively doubled blocks. Returning there identifies a full period and its signed cost.

For shared work, the solver follows each unseen path until a state repeats. It stores consecutive states and cumulative costs. The first path in a component contains its cycle. Each later segment records two offsets so its end agrees with the earlier path at the join, in both position and accumulated cost. Subtracting adjusted prefix sums therefore charges exactly the traversed edges. Division counts whole laps.

Requests ending across several joins before the first path need an ancestor lookup. An iterative reverse traversal answers them together by depth.

Expected time and space are linear in states plus queries. The cutoffs are heuristics. Indexing can explore a long suffix beyond the requested endpoint, and isolated walks may repeat work.
