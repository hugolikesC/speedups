# Postage for a shared collection route

A seller sends two sealed bags of letters at each pickup. Each letter costs the standard rate in cents. An alternate carrier adds a premium per letter for any bag that cannot fit in the regular van. The premium rises after the first half of the pickups, rounded up.

Let D be the larger of 1 and n minus 1. At pickup x, starting at zero, other mail reserves 4Px(D−x)/D² slots, where P is the planned peak. A van with C slots can carry k bags of s letters each when x(D−x) is at most (C−ks)D²/(4P). Rounding this limit down is exact because the left side is integral. Equality fits.

Both bags fit at the endpoints. Near the peak, one or both may need diversion. The model assumes identical bags, no splitting and unlimited alternate capacity. An empty campaign costs zero.
