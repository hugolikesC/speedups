# Deep chains with sparse cycles

These graphs test whether a batch reachability index preserves the direction of a single bridge between long cycles. A chain can also drive a recursive traversal thousands of calls deep.

In the seven-vertex chain, edges from 3 to 1 and from 5 to 3 let vertex 5 reach vertex 1. Moving the second edge’s destination to 4 breaks that return path. Vertex 1 can still reach 5. The same change separates two long cycles in the 4,096-vertex pair. Both versions receive identical requests near the boundaries and across the middle.

Other cases interleave disconnected paths, permute vertex labels and duplicate edges. An independent breadth-first search checks selected answers, including zero-length paths from isolated vertices.
