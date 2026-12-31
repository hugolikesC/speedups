# Sharing a worklist across 128 reachability searches

Every vertex reaches itself. If all remaining queries share a source, one iterative traversal answers them. Otherwise iterative Tarjan search starts at the requested sources and numbers strongly connected components as they finish. Edges between components decrease the number.

A component reaches every component completed during its root's search because each is a descendant. Taking the minimum over those numbers and the least reachable numbers of earlier components reached by outgoing edges gives another certified target. Lower targets and numbers above the source are impossible.

For unresolved queries, the smaller distinct endpoint set supplies batches of 128 bits. Starting from targets reverses the edges. Numbering the resulting graph in topological order lets a bitmap worklist process each reached component once per batch. All predecessors have contributed their bits by then. Reading the requested bits restores query order.

Storage is linear in vertices, edges and queries. Multiple batches can revisit the same edges, and short searches may cost less than setup.
