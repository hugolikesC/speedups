# Cutting one edge per cycle

Short walks run directly. A fixed point costs its charge times the step
count. Sparse batches first try local paths with a shared bound on total
visits. A failed probe switches subsequent long walks to the offline method.

Starting at each unresolved origin, follow successors until reaching a
known state. A return to the current discovery path closes a cycle.
Omit the closing edge and make its source a root. Paths that merge into
older trees attach at the meeting point.

Traverse each tree backwards without recursion. At depth d, exactly d
steps reach the root. For a shorter walk, subtract two costs on the
active path. For a longer walk, add whole laps and a cycle prefix.
Prefixes charge departed states, preserving negative costs and exact
endpoints. Query links occupy unfinished answer slots.

For n states and q queries, expected time and space are O(n + q).
Even one failed probe can require state tables and repeat earlier work.

Run `python3 -IBS -bb check.py`.
