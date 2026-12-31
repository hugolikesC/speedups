# Signed load durations on one timeline

Each interval adds its load at the start and subtracts it at the end. Before applying a change, the sweep credits elapsed time to the current level. Simultaneous changes consume no time. A final boundary includes trailing idle time.

For n events, a dense difference table covers horizons up to 2n. Otherwise the solver sorts endpoints. From 4,096 events onward it samples about 32 intervals. Broad, unordered samples trigger separate sorts within coarse time buckets. Ordered inputs can retain long runs in a single sort. Sampling affects only sorting cost and can misjudge clustered data.

The duration dictionary holds at most 128 times the bit length of n in distinct levels. Dictionary work is normally linear. Flushing partial totals bounds collision costs even under unfavorable hashing. Sorting and merging those totals gives O(n log(n+1)) worst-case work and O(n+1) space overall.
