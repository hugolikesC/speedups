# Sharing routes to a cycle boundary

A single request uses doubling intervals. If an interval returns to its starting state, the solver multiplies the observed cost by the number of complete laps and walks the remainder. Small walks share a budget proportional to graph size before indexing.

For larger batches, follow unseen states to a repeat or an indexed path. Store consecutive states and their signed prefix sums together. Each new path inherits the distance and cost to the same cycle boundary as its parent. Beyond that boundary, division yields whole laps and an offset. Earlier stops use the difference between two remaining costs.

Each path has one jump link. Combining two equal jumps with one parent edge gives lengths 1, 3, 7 and so on. Crossing many short paths can take logarithmic time per request. Index construction and storage are linear in states plus requests. A short walk just above the cutoff can expose an entire long tail.
