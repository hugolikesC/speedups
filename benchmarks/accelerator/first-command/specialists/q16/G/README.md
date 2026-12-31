# Skipping full laps on marked trails

The solver relies on the trail numbering. Access paths point to lower IDs. Forward markers advance by one or two until they wrap to the valley. On a reversible circuit the opposite valley jumps up by more than two, revealing the other end.

On first demand, follow decreasing edges to a known route or a circuit. Index both available directions in travel order with separate prefix sums of signed metres above plan. A decreasing run already on a circuit is now indexed. For each remaining approach marker, record the distance and cost to its entry, reusing previously discovered branches.

Divide the starting offset plus remaining steps by the lap length. The remainder identifies the destination. Complete laps plus the difference of endpoint prefixes give the exact cost.

Very short walks and unfinished approaches use individual steps. Sparse requests use a dictionary to avoid initializing an array across the whole network.
