# Warehouse pick route charges

The specialist sums charges in tenths of a cent over every eligible assignment. It assumes the four fixed integer schemas and the original charge formula. A wave must precede route lock, cart capacity must cover its totes, and the picker must work the route's shift. Duplicate rows count separately.

Group waves by release and tote requirement, retaining counts and totals of lines and units. Group pickers by shift, summing wages and each picker's wage times their own line and unit times.

A binary search places each cart at the largest eligible tote requirement and each staffed route at the latest eligible release. Descending sweeps accumulate all qualifying options. For each wave group, multiply total cart hire by the number of route and picker pairs. Multiply travel time by wage-weighted distance, loading time by wages, and delay and handling charges by the cart count.

For W waves, P pickers, R routes, C carts, U distinct releases and V distinct tote requirements, expected work is O(W + P + (R + U) log(U + 1) + (C + V) log(V + 1)). Auxiliary space is O(W + P). Each call starts empty.
