# Directed reachability with compact component bitsets

Run iterative Tarjan searches from the sources of requests with distinct endpoints. Collapse each strongly connected component to one vertex and remove duplicate edges. Vertices in one component can reach each other. Each remaining edge leads to a smaller component ID. A destination with a larger ID or one outside the explored graph is unreachable from the requested source.

For unresolved requests, give each distinct source component one bit, or use destination components and reverse the edges if that requires fewer bits. Propagate by bitwise union in topological order. Each component receives all its predecessors’ bits before passing them on. By induction each bit marks exactly the components reachable from its seed in that direction.

A flat array reserves space only for bits introduced so far. Transfers skip empty outer words. At 8,192 vertices the bitsets occupy at most 8 MiB. Many distinct endpoints can still require quadratic space. A direct search may do less work for a single request.
