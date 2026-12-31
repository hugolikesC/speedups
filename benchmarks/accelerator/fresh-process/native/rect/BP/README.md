# Split rows at requested key boundaries

For each position window, subtract the count and weight below the lower
bound from those below the upper bound. Empty or reversed key intervals
give zero. Short windows go directly to a scan.

Sort the remaining boundaries and split rows at the median request
boundary. Lower rows fill a buffer from the left, upper rows from the
right. Prefix counts locate each window in both groups. Reflecting the
upper endpoints accounts for their reversed order. Prefix differences
supply the lower contribution whenever a boundary includes that group.

Every boundary above the largest lower key and at most the smallest
upper key selects exactly the lower group. This settles many boundaries
at once when keys are sparse. Each remaining boundary follows one child
with at most half the boundaries. Reusing buffers keeps space linear.

Scattered windows can make sorting and copying wasteful. The algorithm
switches to scanning when the windows cover few rows in total.
