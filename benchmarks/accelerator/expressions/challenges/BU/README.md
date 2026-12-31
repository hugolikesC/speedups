# Comparisons at the lowest key

A threshold of −1,000,000 has no smaller legal key. A search for the preceding bucket can return index −1. Reading that index from a Python list would silently select the last bucket.

Two pairs of cases change only whether ties qualify. In the distance example, including ties raises the lowest group's count from five to six while its sum stays 4,000,001. Checking totals alone misses the error.

Other cases combine an equality with a strict cutoff, count independent choices on opposite sides of one threshold and exclude repeated keys. A matching intermediate row can lose every descendant. A group with cancelling scores still needs its positive count. One impossible edge eliminates all 4,096 selections.
