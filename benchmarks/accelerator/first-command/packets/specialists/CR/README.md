# Planning locker collections in one batch

The solver uses the four fixed locker calculations. It ignores source text and keeps no state between calls. Each visit indexes its tariff by subtracting the first zone number. This requires consecutive zones in price order, with one price per zone.

Expiry, dispatch and arrival split the interval from zero to the last slot into four nonnegative gaps. Symmetry gives each gap a quarter of the combined length across all choices. Storage spans two gaps and courier charges span one. An empty window costs zero cents.

Every parcel shifts once or stays in returns. Only daily offsets change the combined count. We sum offsets over complete periods and a remainder, rebuild just the surviving cohorts, then recover returns by subtraction.

Stop zero leads the first sweep through every stop. Prefix times and whole laps of its repeating suffix give elapsed seconds. Building this index can cost more than tracing one short trip.
