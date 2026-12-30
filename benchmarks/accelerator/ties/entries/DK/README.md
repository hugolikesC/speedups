# Rank within primary groups

A dictionary collects rows by primary key in arrival order. Sorting the distinct keys puts every group in its final position. Only groups that contribute to the requested prefix need a secondary sort. Singletons need no further comparison.

A stable local sort preserves the input order of equal keys. When one place remains, the first minimum wins. For a prefix shorter than the square root of the group size, the algorithm uses the stable selection provided by `heapq.nsmallest`. This cutoff is a heuristic.

Few distinct primary keys keep the dictionary small. Nearly unique keys require many lists, and hash collisions can make grouping expensive. Loading the heap module can outweigh selection savings on small inputs.
