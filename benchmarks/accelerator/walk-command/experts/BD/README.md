# Indexing patrols and spill returns

Each zone starts with one patrol over consecutive waypoint IDs. Following that cycle records the visit order and cumulative departure costs. A spill run advances by one ID until it returns to an earlier waypoint. Reading it backward assigns negative positions. Each prefix is the negated cost of reaching the patrol. Position minus one identifies the shared gate.

Adding the requested steps to the starting position locates the destination. Negative positions stay on the approach. Otherwise division by the period gives the number of wraps and the final patrol position. The answer adds the destination prefix and subtracts the starting prefix from the cost of those wraps.

A zone has at most 215 states, so signed prefixes fit 32 bits. Large products use arbitrary precision. Work and storage are linear in states plus requests. The method requires this numbering and gate structure.
