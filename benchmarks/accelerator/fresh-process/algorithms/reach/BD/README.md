# Batch reachability with source masks

The empty path answers every self query. With at most three other starts
that have outgoing edges, the solver uses breadth-first search. Otherwise
an iterative depth-first search visits the reachable graph. Edges to active
vertices merge unfinished components. Each strongly connected component
closes with a higher number than its successors.

Every vertex in a component reaches every other. Give each unresolved
source component a bit. In descending order, propagate masks to successors
by bitwise OR. All relevant predecessors have already contributed, so a
target gets a source bit exactly when a path from that source exists.
When relatively few targets remain, the solver instead propagates their
bits backwards. Request positions preserve order and duplicates.

Batches hold at most 4096 source bits and shrink for large graphs. Storage
stays linear in vertices, edges and requests. Many sources on long chains
can force repeated scans. For short paths, setup can outweigh sharing.
