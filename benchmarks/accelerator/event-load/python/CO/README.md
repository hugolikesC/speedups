# Count durations between changes

Skip empty intervals and zero loads. Reuse the original triples for starts and add a negated change at each end. Sort once by time. Before applying each change, charge the gap since the previous boundary to the running load. Tied changes contribute no intervening duration, so their order is immaterial.

The load is zero before the first start and after the last end. Setting the initial previous boundary to the last end minus the horizon counts both idle margins in one subtraction.

A table with one more slot than endpoints stores one load per remainder. Repeated matches update its duration. A different load at that slot goes directly into a separate record. One final sort by load brings equal records together for addition.

Collisions can force every gap into the sort. Even then the worst case takes O(n log(n+1)) time and O(n+1) space for n events, independent of gap lengths. Empty and single-event inputs use direct formulas.
