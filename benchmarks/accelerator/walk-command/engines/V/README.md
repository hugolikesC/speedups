# Answering workflow queries by destination cycle

Short requests and simple cycles have direct answers. For the remaining
requests, each forward trace stops at the first previously seen state.
This counts incoming edges within the reached graph. Every source is a
trace origin, so peeling chains from those origins removes every tree
edge. The first trace in each component meets its cycle.

The solver walks each cycle once and explores its incoming trees in
reverse order. The current path gives every ancestor by depth. Prefix
differences give the cost of reaching that ancestor or the cycle.
Longer trips add whole laps and a final arc, including wraparound.
Linked requests at each state retain their original answer slots.

For N states and Q requests, work and storage are O(N+Q). Even sparse
batches can require arrays indexed by all N states. Each path prefix
contains at most 200,000 distinct departures, bounding its magnitude by
2×10¹¹. When the tick count times 10⁶ could exceed signed 64-bit range,
the solver uses arbitrary precision for nonzero lap products.
