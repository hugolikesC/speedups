# Workflow totals with a shared path

Zero steps, one step and self-loops need no graph index. A reusable 16-entry buffer handles short walks and probes longer walks in small batches. A bit mask filters possible repeats. Only matching state numbers establish a cycle.

For longer walks, mark each newly reached state until a path merges or repeats. Reverse the edges before that meeting point. Each resulting tree leads to one cycle vertex. Link pending queries by start through the unfinished destination slots.

An iterative traversal keeps the path back to the cycle. Subtracting two path totals counts precisely the departures before reaching an ancestor. Longer requests add whole cycle totals and a remainder obtained from cycle prefixes, correcting for wraparound.

Time and space are O(n + q). Even one unresolved request allocates links for all n states. Simple paths cost at most 200 billion in magnitude. Products and final sums fit within 70 magnitude bits. Wide arithmetic uses two 64-bit words. Each big integer owns independent storage in one shared allocation, so retaining one answer retains the block.
