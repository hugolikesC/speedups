# Choosing an order for three Boolean tests

`order.run(predicates, rows)` returns a new list containing the matching input objects in their original order. Supply a tuple of three pure, deterministic, total Boolean functions and a nonempty list. Rows may be unhashable, equal or repeated by reference. Evaluation can visit positions out of order, so the tests must be independent of call history.

```python
from order import run

rows = [{"open": True, "units": 6}, {"open": False, "units": 9}]
tests = (lambda r: r["open"], lambda r: r["units"] > 0, lambda r: r["units"] < 8)
selected = run(tests, rows)
assert len(selected) == 1 and selected[0] is rows[0]
```

## Six orders from two parts of the batch

Below 96 rows the supplied order runs directly. Otherwise the selector tests ABC, BCA and CAB on three disjoint blocks near the middle of the first half. It tries BAC, ACB and CBA in the second half. The second set of blocks gets smaller when first-stage timings differ sharply. Every trial contributes to the final answer.

For each block of width `m`, the selector records the first test's elapsed time and number of rejections, then finishes the two remaining tests on survivors. Call the first-stage measurements for A and B `x, fa` and `y, fb`. Swapping A and B leaves exactly the same set of rows reaching C on any given input. If average call costs and rejection counts transfer across nearby blocks, the estimated time for BAC minus that for ABC is

```
(y * fa - x * fb) / m
```

This gives a local estimate for all six orders. A small penalty charges the estimated cost of the leading pair once more when scoring each order. It limits optimism about a second test that happened to be skipped in a small sample. It requires no extra calls. The selector normalizes the scores for block size and weights the local estimate three times as heavily as the estimate from the other half.

For halves of at least 256 rows, the selector also times the first eight positions in the chosen order. If work takes over four times the local estimate and more than 1.6 microseconds in total, it tries three orders on six fresh positions and updates the choice. This can catch a periodic workload where both central samples miss costly rows. Including these checks, at most 94 positions and at most one eighth of the batch are used for learning.

## What is exact

The estimates only select the order. Every position belongs to one trial or one remaining slice. Each predicate slot runs at most once there. A rejection has an observed false result and an acceptance has three observed true results. Concatenating the matches by source interval preserves identity, duplicates and order. Nothing persists across batches.

The selector performs at most three calls per row. Temporary slices and the result can use linear space. A good fixed order can win on cheap tests. Timings can be noisy, nearby blocks can have different distributions, and a predicate can cost much more on some rows than others. The bound on trial positions does not bound their share of elapsed time.

Run `python3 -B check.py` here with Python 3.10 or later and assertions enabled. The checks use generated inputs and the standard library.
