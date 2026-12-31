# Range totals with a compressed wavelet matrix

The batch shares duplicate answers and scans short windows directly. Requests sharing a position window or key interval can use one-dimensional prefix sums.

For the matrix, each key belongs to the band given by the number of requested bounds at or below it. Keys in one band satisfy identical comparisons. Removing empty bands preserves their order.

Each level stably separates rows by one bit of the band number. Prefix counts map a window into both children. A one bit in a cutoff includes the zero child and continues through the one child. Subtracting the two strict cutoff totals gives the requested half-open range.

Each weight contributes one plus the weight times a power of two larger than the row count. Low bits recover counts and shifting recovers signed sums. Processing all requests together keeps storage linear. Many distinct bounds and little overlapping work can make setup costlier than scans.
