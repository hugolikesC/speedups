# Finding the first eligible dispatch morning

The expression gives the shipment count before day x as P(x) = ax² + bx. Its daily increase equals the parcel count on day x. Both coefficients are positive, so each target T has a unique first eligible morning.

The last ineligible morning satisfies P(x) ≤ T − 1. Take the integer square root of b² + 4a(T − 1), subtract b and divide by 2a, rounding down. Adding one gives the first eligible day, including exact hits.

Subtracting cumulative counts gives the parcels in each paid interval. If both tiers start together the standard interval is empty. The bonus condition compares P(x − 1) with the upper target. It holds on exactly the first premium day, if one occurs.

The shortcut assumes this increasing two-tier contract. It uses at most two integer square roots and a fixed number of integer operations. The independent check bisects each guard and sums daily charges between its changes.
