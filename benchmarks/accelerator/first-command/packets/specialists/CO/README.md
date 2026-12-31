# Four calculations for flower stalls

Rebate thresholds arrive in increasing order. Small tables scan tiers
until the first ineligible one. For larger tables the solver sorts orders
by crate count and adds each tier once. For each bouquet size it tracks
the rate per crate and subtracts the value of crates before each threshold.
The cutoffs for sorting are heuristics.

Every grade occurs equally often among distinct triples. The average
grade is halfway between the lowest and highest. Doubling the sampler
cost before multiplying by the triple count keeps the arithmetic exact.

Rentals conserve buckets. Three shifts replace all opening cohorts.
One further schedule then gives the cash change for every complete
cycle and the balances for the remaining shifts.

Each trolley reaches a circuit after one departure. The solver records
each visited circuit once and uses cumulative counts to find the net
buckets collected over whole and partial laps. Longer feeder paths would
violate this assumption.
