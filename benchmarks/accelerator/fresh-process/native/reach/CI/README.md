# Grouped directed reachability

Count distinct sources and targets. Group requests by the endpoint with fewer distinct values, keeping each original output position. Ties favor sources. When grouping by target, build the reversed adjacency lists in one contiguous array. Reversing every edge turns each path from source to target into a path from target to source and vice versa.

One breadth-first search serves each group. The root is reachable in zero steps. A negative mark identifies each distinct outstanding goal. Discovery replaces it with a positive mark. Each root uses a different pair of marks, so earlier searches need no cleanup. Stop when all goals are found or the queue empties. At exhaustion every edge leaving a discovered vertex has been explored, so remaining goals are unreachable.

Storage is linear in vertices, edges and requests. One unreachable goal can require scanning the entire reachable region. Different groups may repeat that work.
