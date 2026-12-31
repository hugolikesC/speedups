# Matching rows with different frequencies

Each case uses the same distinct rows in every table. Frequencies differ, so caching a sum by the set of rows can change the result. In `swapped`, the first columns are 2, 2, −1 and 2, −1, −1. Summing the first value minus the second over nine independent pairs gives 9. Deduplicating gives zero.

Even identical column histograms can hide different pairings. In `joint`, the sums of products within rows are 2 and −2. The expression totals 24. Other cases exercise unused copies, proportional frequencies, large signed powers and independent choices from identical table objects.
