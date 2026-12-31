# Exact durations from signed endpoint changes

For n events, add the load at each start and subtract it at each end. If the horizon is at most 2n, index changes by time. Otherwise sort endpoints once by time and reuse consumed entries for completed spans.

Before applying a change, record the previous load for the elapsed time. Simultaneous changes consume no time, so only their combined effect reaches the next positive span. The sweep starts at zero and includes any trailing idle interval.

A histogram indexed from the smallest observed load uses at most two slots per span. If the range is wider, try dividing all offsets by their greatest common divisor. This preserves order and equality. If the scaled histogram still exceeds the limit, sort spans by load and combine neighbours.

Worst-case time is O(n log(n+1)) with O(n+1) space. No hash table is required. Irregular sparse loads can incur a second sort.
