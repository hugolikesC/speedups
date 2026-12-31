# Alternating charges on deterministic walks

A cost belongs to the state being left. Opposite charges can cancel for a whole lap, concealing a wrong endpoint. Zero charges can hide a missed step too. The checks compare both parts of each answer in request order, including duplicates.

One case needs only zero or one step per request, so a direct lookup has little overhead. Other cases include paired charges with zero or one unit of drift, an odd cycle with two consecutive positive charges, and walks that cross the signed 64-bit boundary. A tail of 4,097 steps tests arrivals immediately before and after entering a balanced cycle. Branches with alternating costs merge into a self-loop.

The expected values use pair counts, prefix sums and differences of vertex potentials. A separate checker detects the first repeated state, skips whole laps and follows the remaining transitions literally.
