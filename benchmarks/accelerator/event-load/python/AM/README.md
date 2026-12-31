# Counting durations with packed endpoints

Each interior endpoint stores its tick above 21 bits holding the signed change plus 1,048,576. Every allowed change fits, so integer sorting orders endpoints by tick. Events starting at zero set the initial load. Stops at the horizon need no update.

The sweep credits the previous load only when time advances. All changes at the same tick therefore take effect together. The final span completes the horizon, including idle time. When the horizon is at most twice the event count, a difference list combines changes before the sweep and avoids sorting endpoints.

Dictionary updates take constant time on average. At 8,192 distinct loads the sweep moves partial totals into a list, bounding collision costs even for unfavorable hashes. Sorting and merging these totals in place recovers one duration per load. Spilling adds memory traffic on diverse loads. For n events, worst case time is O(n log(n+1)) and space is O(n+1).
