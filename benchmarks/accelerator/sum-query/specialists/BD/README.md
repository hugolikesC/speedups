# Pricing weekend rail legs in one batch

This control fixes the three tables and two equalities in the rail query. Parties match legs by outing and fares match legs by code. Quantities, prices, journeys and supplements may be signed integers. Repeated rows count separately.

Sum the adult, child and bicycle quantities by outing. For each fare code, keep three price sums and a row count. When codes are unique, the original rows supply those sums directly. With duplicates, even two fares whose prices cancel still incur two seat supplements.

For each leg, add the supplement times the fare count to both passenger price sums. Multiply each adjusted price by its passenger total, add the bicycle charge and multiply by the journey count. Distributivity gives the same contribution as visiting every matching party and fare for that leg.

A single leg requires only two filtered scans. Otherwise, for P parties, L legs and F fares, expected work is O(P + L + F) with ordinary dictionary lookup and unit-cost arithmetic. Extra space is O(F + min(P, L)). Each call builds its own tables.
