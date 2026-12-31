# Counting printed and packed newspapers

A local press alternates between city and county editions. One tick completes one edition. Each order specifies a number of bundles of 25 saleable copies and an allowance for setup rejects. The press counter includes every copy. The packing counter excludes rejects. The last run records gross copies for the most recently completed edition.

The first two field pairs hold the upcoming orders in printing order. After updating both counters the press swaps the orders. A synthetic starting state may already include completed runs. Bundle sizes and reject counts remain fixed for each edition.

After t ticks the first order has run ceil(t/2) times and the second floor(t/2) times. The counters grow linearly. For positive t the largest coefficient is 25 × ceil(t/2), requiring at most 54 bits through 10¹⁵ ticks. Long projections test integer arithmetic. They omit demand changes, downtime and variation in press waste.
