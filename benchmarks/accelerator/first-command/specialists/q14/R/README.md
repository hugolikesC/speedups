# Counting pairs of moves on tile deliveries

Charge every loaded move the first move's cost. Each earlier move on the same trip adds one more increment of tether resistance. The extra work therefore depends on how many pairs of moves belong to one trip.

Number the grid intervals on an axis from zero. A move and its destination coordinate form two increasing indices. Two moves on that axis and their destination form three. Write P and Q for the numbers of ways to choose two and three indices from n. Counting both axes and all choices on the other axis gives 2nP moves and 2nQ parallel pairs. Perpendicular pairs contribute P² by choosing each axis independently.

The result is exact in microjoules. It assumes one loaded corner trip per tile, uniform pitch, constant rolling resistance and linear tether drag. Only integer operand sizes grow with the grid.
