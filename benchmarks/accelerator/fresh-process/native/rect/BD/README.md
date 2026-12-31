# Counting and summing rows by position and key

Scan windows of at most 32 rows directly. Also scan the remaining windows if their combined lengths fit within three passes over their span. These thresholds limit setup for small batches.

Otherwise, sort the distinct key bounds of the remaining requests. Consecutive bounds define half-open bins. Every key in a bin satisfies exactly the same key ranges. Sweep rows in position order, updating a Fenwick tree of counts and signed weight sums by bin.

At each window boundary, subtract two tree prefixes to select the requested bins. Take both readings before processing the corresponding row. Subtracting the opening reading from the closing one leaves precisely the rows in the window. Rows outside all active windows can be skipped because their contributions would cancel.

For n rows and q requests, work is O((n + q) log(q + 2)) and storage is O(n + q). Each batch pays for its own planning.
