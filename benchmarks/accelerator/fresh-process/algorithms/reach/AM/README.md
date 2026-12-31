# Reachability with selected endpoint masks

Every vertex reaches itself. A few origins need only direct searches. A shared destination allows one reverse search.

Otherwise an iterative depth-first search starts at requested origins. Returning to a live vertex merges pending roots. Each strongly connected component closes after its outgoing neighbors, so every arc between components points to a smaller number.

A root reaches every component closed during its exploration. This gives a consecutive interval of positive answers, extended by touching child intervals. The smallest reachable number follows from the outgoing neighbors and rules out lower targets.

For unresolved pairs, assign bits to the smaller set of distinct endpoint components. Propagate source bits along arcs or target bits backwards. Processing in dependency order makes each bit represent exactly one endpoint's reachability.

Batches of 4,096 bits keep storage linear. Scattered endpoints with many gaps can require repeated graph passes. For short paths, preprocessing may outweigh a direct search.
