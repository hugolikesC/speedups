# Load durations from net changes

Each start adds its load and each end subtracts it. Between consecutive boundaries the running sum is constant, so the sweep credits elapsed time to that level before applying the next change. Tied changes consume no time. Starting at zero and accounting for the final gap includes idle periods.

Batches of zero or one event take direct paths. If the horizon is at most the event count, a list stores boundary changes. Otherwise a dictionary combines changes until it holds over 512 distinct timestamps. The solver then sorts the compressed prefix together with the remaining endpoints.

The main sweep accumulates the first 512 levels and stores excess spans in consumed list slots for sorting and merging. Dictionary operations cost expected constant time. Fixed caps bound collision costs even for hostile keys. Overall time is O(n log(n+1)) with O(n+1) space. Many distinct levels can force a second sort. The cutoff is a heuristic.
