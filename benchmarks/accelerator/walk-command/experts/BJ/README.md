# Library tote charges across shuttle laps

Each district has at most 87 stops. A pickup reaches one circulating shuttle within seven departures. Short trips use direct updates. For longer trips, a walk stops at the first repeated or indexed stop. A repeat identifies the shuttle. The solver stores its stops in travel order with the cost before each departure and the total per lap. Pickup prefixes also answer trips ending before transfer.

Add the remaining legs to the boarding position. Dividing by the shuttle length gives the number of crossings of position zero and the destination index. Charge one lap per crossing, then add the destination prefix and subtract the boarding prefix.

Each shuttle is indexed once per call. Work and space are linear in stops plus requests. Prefixes fit signed 32-bit integers. Lap charges outside ±9,000 use arbitrary precision before multiplication. Each answer owns its magnitude.
