# How long each load lasts

Add each load at its start and subtract it at its end. Between consecutive changes the load is constant. Credit that load with the distance between the times, starting at zero and finishing at the horizon. This accounts for every tick, including idle gaps.

For n events and a horizon of at most 2n, a difference array avoids sorting times. Otherwise a dictionary combines changes. When it fits, only distinct interior times with nonzero changes need sorting.

If the dictionary exceeds 256 times the bit length of n, save its entries and clear it. Sort the partial changes together. Equal times contribute no intervening duration. Duration totals use the same batching rule and merge by load.

Dictionary access takes expected constant time. Bounding tables to logarithmic size keeps even linear collision probes within O(n log(n + 1)) total work. Batching can increase the number of entries sorted. Space is O(n + 1).
