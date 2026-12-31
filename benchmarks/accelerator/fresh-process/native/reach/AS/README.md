# Directed reachability with two frontiers

For up to four requests, search directly from each source. Larger batches start an iterative depth-first forest at the most frequent endpoint. Each vertex reaches its entire subtree, including itself.

Group vertices into blocks in exit order. When a vertex exits, all its neighbors have exited except possibly open ancestors. Keep the block open until the outermost such ancestor exits. Every completed prefix is therefore closed under outgoing edges. No path can lead to a later block.

Build the reverse forest only when the forward labels leave a question open. A shared root of the source’s reverse tree and the target’s forward tree proves a path.

For unresolved pairs, expand the frontier with fewer edges to scan. Meeting proves reachability. Labels discard only impossible continuations, so exhausting either side proves failure. Cache these answers within the batch. Storage is linear in graph and batch size. Each distinct pair may require a full traversal.
