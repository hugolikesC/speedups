# Group reachability requests at the less varied endpoint

Answer self-pairs immediately. Group unresolved pairs by source, or by destination when there are fewer destinations. Reversing every edge and request preserves reachability. A pair table restores duplicates in request order.

Each group shares one breadth-first search. Negative stamps identify its distinct targets. Discovery replaces a negative stamp with a positive one, so parallel edges cannot count a target twice. Stop at the last hit or when no reachable vertex remains.

We charge each expanded vertex and its entire adjacency list. After four graph scans by this measure, if more than four groups remain, iterative Kosaraju decomposition merges mutually reachable vertices. Each root seeds one bit. Propagating bits from predecessors in topological order marks exactly which roots reach each component. Blocks of 1,024 roots keep storage linear.

Building the transpose can outweigh short searches. Many roots can require several passes over the component graph.
