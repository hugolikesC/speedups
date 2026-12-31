# Pruning reachability queries with topological intervals

A few sources need only direct searches. A common target allows one
reverse search. Otherwise, iterative depth-first search starts at requested
sources. Edges back into the pending stack merge roots of strongly connected
components. Vertices in one component reach each other, including themselves.

Components receive numbers as they close. Every arc between components goes
to a smaller number. Each root reaches every component closed since its
discovery, giving a contiguous interval of positive answers. Adjacent or
overlapping successor intervals can extend it. Each component also inherits
the smallest number reachable through any successor. Targets below this
minimum or above the source number are impossible.

For remaining pairs, propagate bits forward from sources or backward from
targets, choosing fewer distinct endpoints. In topological order, each union
extends paths by one edge. Batches of at most 4096 bits keep storage linear.
Many unresolved endpoints can require repeated graph passes.
