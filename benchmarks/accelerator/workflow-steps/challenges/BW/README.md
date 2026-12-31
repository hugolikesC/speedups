# Distinct starts on a single rotating workflow

Every request in a batch starts at a different state of the same cycle. Caching by start gives no hits. Reusing work across starts requires keeping track of each position in the rotation. One batch asks for only nine moves across 4,099 states, so building a full index may cost more than walking.

The cases distinguish a zero lap balance from a zero partial sum. They also cover shared destinations with different charges, signed totals beyond 64 bits, parity and sparse charges on either side of a wrap. Each step charges the state being left.

Expected answers subtract two cumulative totals in the original cycle order. The independent checker reconstructs predecessor links from the supplied successors, charges the nearest whole number of laps and walks the difference forward or backward. It also simulates short requests literally.
