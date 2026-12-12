# Choosing the order of three filters

`order.run(predicates, rows)` takes a tuple of three pure, total, deterministic
Boolean predicates and a nonempty list. It returns the matching original
objects in order, preserving repeated references. Rows can be unhashable.
All decisions and measurements are local to one batch.

## Using the observations

Very short lists use the supplied order. Otherwise a small sample evaluates
each predicate once per position and immediately emits every match. The
sample measures each call separately, keeping its cost with the outcomes
on that same row.

For order A, B, C the estimated work adds three quantities.

* Time spent on A across the sample.
* Time spent on B on rows where A passed.
* Time spent on C on rows where both A and B passed.

This handles overlapping rejections and allows a test to be expensive
specifically on rows another test excludes. The six scores use the same
observations. With `m` sampled positions, the three terms receive weights
`2m + 2`, `2m + 1` and `2m`. This slightly favors inexpensive early tests
in close decisions. The relative adjustment shrinks as the sample grows.

Small or cheap jobs can finish in one comprehension. Otherwise equal-sized
blocks use the chosen order and short-circuit on the first rejection.
A change in elapsed time can trigger a fresh sample on upcoming positions.
One extra check is allowed if the observed work appears large enough to
pay for it. This can reveal a faster alternative even if the current order
still takes the same time.

## Correctness and limits

The position advances by the actual number of sampled rows or by the length
of a finished block. No position is revisited. Every accepted row has three
successes and every excluded row has an observed rejection. Timing changes
only which tests run and in what order. The algorithm uses linear time in
the number of positions apart from predicate costs, with at most three
calls per position.

Timing and sampling cost real work. Rare events, short phases and noisy
clocks can produce poor choices. A favorable fixed order can be faster,
especially for tiny batches, cheap tests or a very selective first test.

## Check

Run `python3 -B check.py` with Python 3.10 or later. The 100 generated
batches cover correlated and changing outcomes, all eight truth patterns,
unhashable rows, repeated references, repeated predicate slots, identity,
ordering and call bounds. Distinct objects allow exact per-position checks.
Repeated identities allow only aggregate checks across their occurrences.
