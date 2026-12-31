# Count and weigh rows with a key sweep

Short windows and batches with little overlap use direct scans. When all remaining requests share one key interval, a single prefix table suffices.

Otherwise, put request boundaries before rows and sort stably by key. Large batches use up to four bytewise radix passes. A boundary therefore sees only smaller keys. Subtracting the lower snapshot from the upper includes rows equal to the lower bound and excludes those equal to the upper. Signed weights accumulate in 64 bits.

A Fenwick tree stores counts and sums by position. Positions between consecutive request endpoints always enter a window together, so they share one cell. Equal keys retain position order, letting consecutive updates to one cell combine. The two prefix walks stop where their paths meet.

Storage is linear. Distinct endpoints leave little room for compression, and sorting can cost more than scanning moderately overlapping windows.
