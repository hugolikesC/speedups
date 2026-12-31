# Directed reachability with projected bit sets

A single source needs only an iterative search. Otherwise iterative Tarjan traversal visits vertices reachable from requested sources and numbers strongly connected components as they finish. Every edge between components points to a smaller number.

A component reaches every component completed during its root’s search. Adjacent reachable intervals from its children can extend this range. Taking the minimum of its own number and its children’s reachable minima rules out every lower target.

For unresolved pairs, choose the side with fewer distinct components. Give each one a bit. Propagate unions forward from sources or backward from targets. In topological order each bit arrives exactly where a path exists in that direction. Rows omit words whose bits cannot yet arrive.

At 8,192 vertices the matrix needs at most 8 MiB. With 128 words per edge and 49,152 edges, propagation uses at most 6,291,456 word unions. Even a small batch can require visiting the entire graph.
