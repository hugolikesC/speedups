# Sharing deterministic walks at different offsets

A single walk checks for a return to the first state of successively doubled windows. A return lets division skip complete turns. Short walks bypass indexing under a linear work budget.

The first recorded path in each component contains its cycle. Later paths stop at the first known state. Prefix sums give the signed cost between positions. A new branch inherits the distance and cost from its junction to the first path. Any starting offset can then reach the cycle by arithmetic.

Some walks stop in earlier branches. An iterative traversal records ancestors by distance to the first path. It processes deeper junctions first so siblings retain the ancestor positions they need. Subtracting the target’s remaining cost from the start’s gives the answer even with negative costs.

Each recorded state enters the index once. Expected work and storage are linear in states plus requests. Discovering a long path can cost more than walking a few steps directly.
