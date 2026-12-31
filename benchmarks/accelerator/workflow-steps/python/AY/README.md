# Expose only the transitions requested by the batch

Short walks and one-state or two-state cycles have direct answers. A few starts can trace their orbits with a bounded allowance. For larger batches, pending output slots link queries by starting state, with the longest request first.

Walks of at least n steps must repeat. Shorter walks stop when their requested transitions run out. When two walks merge, weighted jump links skip the shared segment and preserve its length. A later request can extend an unfinished segment. Closing a cycle removes one edge from the reversed graph.

An iterative traversal keeps the current path and signed cumulative costs. Indexing back along that path and subtracting two totals answers any walk ending before the cut. Longer walks add complete laps and a cycle prefix. Costs include the departure state.

Storage is linear in states plus requests. Discovery uses path halving with at most logarithmic amortized overhead. Array setup and partially traced orbits can cost extra on sparse batches.
