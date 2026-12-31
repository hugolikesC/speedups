# Answering weighted walks by cycle position

Short trips and immediate cycles can bypass graph setup. Sparse requests of at most 32 steps check exact state identities before skipping repetitions. Other requests form buckets by starting vertex, using the destination array for temporary links.

Follow each new start until reaching an earlier walk or repeating a vertex. The latter identifies a cycle. Reverse only the edges leading into cycles. A depth-first traversal from each cycle position keeps the current path and its departure sums. Moving t levels towards the cycle subtracts two path sums and excludes the destination.

For longer trips, add the entry position to the remaining distance. Division by the cycle length gives whole turns and a final position. Add the destination prefix and subtract the entry prefix.

Work and storage are O(n + q). One long request can still require a graph-sized index. Prefix magnitudes stay within 2 × 10¹¹. Even after rotation, the repeated cost fits 128 bits. Each signed result uses a separate big.Int and its own magnitude storage.
