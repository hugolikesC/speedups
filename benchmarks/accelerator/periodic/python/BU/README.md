# Folding adjacent updates across a schedule boundary

Short jobs run directly. A scalar schedule uses the geometric sum of its complete periods. For larger states, the solver removes exact repetitions of a shorter schedule. When matching steps straddle the boundary, it rotates the schedule and applies the original opening first. This preserves order even for resets.

Each run of identical updates contributes binary powers of one sparse affine map. The opening and final partial runs reuse those powers. Five increments, four observations and seven increments become runs of four and twelve after rotation. Building that period takes seven map compositions instead of fifteen.

For a period map with linear part A, every positive order of forward differences evolves by A. Equal second differences therefore repeat forever. Summing their blocks gives a quadratic jump. A vanishing higher difference proves a finite Newton expansion. Otherwise repeated squaring handles the remaining periods.

A dense composition costs cubic work in the field count. The number of compositions grows logarithmically per run and with the period count. Sparse rows may become dense and large integers cost more.
