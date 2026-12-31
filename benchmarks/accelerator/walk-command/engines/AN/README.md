# Cutting one cycle edge per workflow

The solver answers walks of up to two steps and starts on self-loops directly. From each remaining start it labels unseen successors until it meets an earlier walk or repeats a vertex. In the latter case the labels give the cycle length. Removing the closing edge leaves a tree pointing toward its departure vertex.

A reverse traversal keeps ancestors and signed costs to the root on a stack. Moving up t levels subtracts the destination’s cost to the root from the starting cost. Longer walks reach the root, traverse whole laps and finish at a precomputed cycle prefix. Query indices preserve output order.

Each simple path or cycle costs at most 200 billion in magnitude. Signed 64-bit arithmetic suffices when the step bound guarantees it or the absolute average lap cost is at most 9,000. Larger products use big.Int. Each answer owns its digits.

Time and space are linear in states plus queries. A single request can still require indexing a long path.
