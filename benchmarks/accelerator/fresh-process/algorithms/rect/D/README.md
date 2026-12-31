# Weighted ranges in one key sweep

Group identical requests and restore their original order at the end.
Empty ranges give two zeros. Short total window lengths favour direct scans.

Otherwise split positions at request boundaries and omit unused gaps.
Each window contains whole cells. Sweep key bounds in ascending order.
Add each relevant row at the first bound strictly above its key.
A Fenwick tree sums cells by position. Subtracting the lower reading
from the upper includes the lower key and excludes the upper.
When few bounds add rows, rebuilding prefix sums can fit a linear budget.

Each row contributes one plus its weight times a power of two larger
than the row count. The remainder gives the count and floor division
recovers even negative sums.

For N rows and Q requests, expected time is O((N+Q) log(N+Q)) and space
is linear. Sorting and indexing can outweigh scanning near the cutoff.

Run `python3 -IBS -bb check.py` to compare against direct filtering.
