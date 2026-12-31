# Counting time at each load

Sort the intervals by start time. Python’s adaptive sort can reuse ordered runs. Ignore zero loads and empty intervals. If the next active interval starts at or after the current end, the current duration belongs entirely to its own load. Subtract it from the idle budget.

At the first overlap, reserve the remaining timeline for a sweep. Sort just those remaining intervals by end time and merge the two orders. Between successive boundaries the net load is constant. At equal times apply every change before counting another span. A final marker at the horizon closes the last span. Add any earlier idle time to the zero bucket.

Dictionary updates take expected constant time. To bound collision costs, flush every 4,096 distinct levels and merge the partial totals by sorting. This costs extra space on diverse loads. Worst-case time is O(n log(n+1)) and space is O(n+1) for n events, independent of the horizon.
