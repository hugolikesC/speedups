# Sweeping positions with a packed Fenwick tree

Repeated requests share one answer. Short windows and batches with little overlap use direct scans. Otherwise the sweep indexes distinct keys or gaps between request bounds, whichever gives fewer bins. No query splits a bin.

Each row contributes its weight times a power of two plus one. The power exceeds the swept span. The low bits therefore recover the count and a right shift recovers the sum, even for negative weights.

At each position boundary the tree gives the total in the requested key range. Subtracting the left boundary value from the right keeps exactly the qualifying rows. The sweep skips gaps with no active requests and can combine long runs between events into one histogram.

With n rows, q requests and m bins, expected work is O((n + q) log(m + 2)) and space is O(n + q). Widely separated clusters can waste setup work on unused rows.
