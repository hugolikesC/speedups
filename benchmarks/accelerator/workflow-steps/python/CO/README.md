# Sharing deterministic walks across merging paths

Short walks run directly. A single query uses constant extra space, checking for a return to a checkpoint over successively doubled intervals. Once an interval starts inside the cycle and spans a lap, the repeated state identifies both period and cost.

For batches, each newly encountered path occupies a contiguous run with prefix sums. It ends on a cycle or joins an earlier run. Two offsets recover the distance and signed cost from any position to a fixed return to the cycle entrance. Subtracting costs gives shorter walks. Whole laps and the remaining prefix give longer ones.

Each run keeps one shortcut. Two equally long shortcuts combine with a parent edge, giving lengths 1, 3, 7 and so on. Overshooting a target splits a block into two smaller blocks after one edge. Lookup costs O(log n) across merges and constant work within a run.

For n states and m queries, time is O(n + m log(n+1)) and space is O(n+m). Each state enters the index at most once, sometimes beyond requested endpoints.
