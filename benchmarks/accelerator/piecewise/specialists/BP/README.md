# Dispatch charges from cumulative capacity

With s opening spaces and 2g additional spaces per wave, the first k waves offer k(s + g(k − 1)) spaces. Find the largest k whose capacity is at most the order count minus one using an integer square root. This handles exact fills. If orders exist, the depot books one more wave, subject to the horizon. All reserved spaces incur a charge.

Waiting costs start after service. Only the first k waves leave parcels waiting. Their combined backlog equals k times the initial orders minus the sum of their cumulative capacities. The latter is k(k + 1)(3s + 2g(k − 1))/6. A second prefix at the rate change separates regular and late waits.

This fixed calculation assumes no new arrivals and the given increasing schedule. Run `python3 -IBS -bb check.py path/to/workload.py` for direct comparisons, independent binary searches and exact quadratic sums.
