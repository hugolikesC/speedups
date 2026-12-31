# Toll totals by weight class

Each route contributes the sum of its billed kilometres multiplied by the respective crossing counts. Each rate card contributes two totals of scheduled convoys, one for daylight and one for overnight. These factors are independent because a truck follows the same route on every operating day.

Multiply each rate increment by the matching convoy total and add it to the bucket for its threshold. All thresholds are multiples of 500 kg. Consequently a truck reaches a threshold exactly when its weight rounded down to a multiple of 500 reaches it. An inclusive prefix sum gives both cumulative rates for every truck weight through 44,000 kg.

For each load, multiply the two rates by their truck counts and scale their sum by route distance. The result is exact cents. Each table needs one pass. Storage covers dense route and card identifiers starting at zero plus 89 weight buckets.
