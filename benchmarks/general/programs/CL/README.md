# Reuse threshold decisions across a batch

A deterministic calculation sometimes reads its parameter only through
comparisons `limit >= integer_boundary`. Learn how far the parameter can
increase before a decision changes. Run the calculation once per discovered
interval and return its immutable answer for every query in that interval.

## Batch contract

A payload is `(kind, records, queries)`. Records and queries are tuples.
Queries are nonnegative integers in any order. All are available together
and each starts from scratch. The result tuple preserves order and duplicates.

* `layout` takes positive integer box widths. Pack consecutive boxes greedily
  up to the queried width. An oversized box occupies a line alone. Return
  each line's exclusive end index, including the last.
* `trail` takes integer coordinate pairs. Keep the first and last point,
  and keep an interior point when its squared distance from the last kept
  point exceeds the query. Return the indices in order, without repeating
  the endpoint of a one-point trail.
* `queue` takes nonnegative integer pairs of service and arrival sizes.
  Start empty. Service drains available work before each arrival. Accept
  the entire arrival if it fits the queried capacity, otherwise reject it.
  Return the final load and the tuple of rejected indices.

```python
from trial import optimized

job = ("layout", (3, 1, 4), (7, 3, 4, 7, 8))
assert optimized(job) == ((2, 3), (1, 2, 3), (2, 3), (2, 3), (3,))
```

At width 4, adding the third box would require width 8. Every width
from 4 through 7 follows the same path.

## Method and controls

`direct` runs a plain scan per query. `strong` evaluates each distinct query
once and builds an application index inside the call. Layout jumps to line
ends with prefix sums and binary search. Trail builds lists of increasing
distance records lazily for each visited origin. Only a record high can be
the first distance above a tolerance. Queue replays once without a limit
and uses peak loads to jump to the first rejection. Until that event, the
limited and unlimited queues agree. It simulates the remaining suffix.

`optimized` sorts distinct parameters and substitutes a comparison recorder
for the next uncovered value. Successful comparisons stay true as the
parameter increases. The smallest failed boundary is the first possible
change. Below that boundary, induction on the comparison sequence gives
the same earlier decisions, hence the same later boundaries and output.
This also covers boundaries that depend on previously accepted items.
Binary search locates the next uncovered query. After three consecutive
intervals covering only one distinct value each, the remaining queries
use the same index as `strong`. The completed prefix is preserved.

The calculation must be pure and observe the parameter only through the
specified comparison. Returning the parameter, using it in arithmetic,
or changing the data between queries would invalidate the rule. Equal
outputs at two sampled endpoints alone would not certify the interior.

## Costs and limits

For N records, Q queries and U distinct parameters, direct takes O(QN + Q)
time. With R recorded scans and no fallback, the sweep uses expected
O(Q + U log(U+1) + RN) time and O(U + Q) references plus the distinct
answers. Every comparison on a recorded scan runs Python tracking code.
All methods construct the full output tuple. Repeated answers may share
immutable storage. No index survives a call.

The layout and queue indexes take linear setup and space. Layout spends
O(log(N+1)) per line end. Queue spends a binary search plus the suffix
length per distinct query. Trail links can take quadratic time and space
to build in the worst case, then a binary search per retained step.
Fallback pays for index construction in addition to discovery. The
three-singleton rule can miss later reuse, and alternating small groups
can keep expensive recording active.

The first three trials sample nearby settings around four nominal values.
The adverse layout spreads queries across many different line breaks.
For mostly distinct paths the index or a direct scan can be preferable.

Run `python3 -B check.py` with Python 3.10 or later. It verifies both
seeds, compares full results to independent formulations, enumerates
short inputs and checks skipped integer thresholds explicitly.
