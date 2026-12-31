# Sharing paths through a deterministic workflow

A new walk stops at an indexed state or its first repeat. Branches share the indexed suffix. For n states and q queries, each provisional walk can discard at most n/q departures, bounding discarded traces by n overall.

Each cycle vertex stores the negated sum of preceding departures. A tail vertex adds its cost to its successor’s value. Subtracting the endpoint value from the start value and adding one cycle cost per wrap therefore gives the exact total.

Each tail vertex stores one jump. Prepending an edge combines two equal leading blocks when possible. Block lengths are powers of two minus one, increasing except for a possible leading pair. Splitting a partial block takes one edge and leaves two smaller blocks. At most one needs further splitting at each scale.

Work is O(n + q log(n+1)). Storage is linear, though one long request can allocate the full vertex array. Two stored sums differ by at most 400 billion. The solver reserves that margin before multiplying in signed 64 bits and uses arbitrary precision for larger totals.
