# Compressor service accrual from one integer square root

The tariff stores the full lease’s wear points P in the quadratic test’s constant term, which equals 2 − P. Hour h earns the ordinary rate while h(h+1) is strictly below P. For integer hours this means (2h+1)² ≤ 4P − 3. Subtracting one from the integer square root and halving with downward rounding counts exactly those hours. A tie therefore earns the higher rate.

Charge all points at the higher rate and subtract the difference on the triangular sum of ordinary hours. Add the base charge, the signed credit for covered hours and the inspection fee if its index falls within the lease. An empty lease costs zero.

This calculation assumes the supplied tariff structure. Checks compare short leases directly, including simultaneous inspection and rate changes. Independent checks locate transitions by binary search and sum each arithmetic progression through lengths of 10¹⁵.
