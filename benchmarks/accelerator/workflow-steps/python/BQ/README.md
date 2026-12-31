# Sharing paths across deterministic walks

Walk up to eight steps directly. A single long query uses doubling checkpoints. Returning to a checkpoint proves that its cost increment repeats on every lap. A small batch can use the same shortcut under a shared allowance of steps.

For other queries, record unseen states in forward order with their cumulative departure costs. A new path either closes a cycle or joins an earlier path. At a join, align the end index and cumulative cost with the recorded destination. These offsets let every position on the path use the same cycle and lap cost. Division gives complete laps and the final position within the cycle.

Walks stopping before a cycle can cross many paths. After a bounded number of lookups, defer them. Traverse the tails backwards, keeping the current ancestor at each distance from the cycle. Subtracting aligned prefix costs gives the requested total.

Time and space are O(n + m). Discovering an entire path can cost extra for short requests.
