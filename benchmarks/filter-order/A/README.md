# A short pilot for three filters

`order.run(predicates, rows)` takes a tuple of three pure, deterministic, nonthrowing
Boolean predicates and a nonempty list. It returns a fresh list of the original
matching objects in input order. Repeated references retain their multiplicity.
Rows may be unhashable. Neither input is modified.

```python
from order import run

rows = [[4, "open"], [7, "closed"], [6, "open"]]
tests = (lambda r: r[0] >= 5, lambda r: r[1] == "open", lambda r: r[0] % 2 == 0)
matches = run(tests, rows)
assert len(matches) == 1 and matches[0] is rows[2]
```

## How the pilot pays for itself

A cheap test that often rejects a row can save two expensive calls. The best
second test depends on which rows survived the first. Two filters that reject
the same rows can each look good alone while the second adds almost nothing.

For an order `i, j, k`, let `t` be the measured cost of each test on the same
sample, `R_i` the number rejected by `i`, and `R_ij` the number rejected by
either `i` or `j`. The estimated savings relative to doing all three tests,
up to a common scale factor, are

```text
R_i * t_j + R_ij * t_k
```

For a fixed last test, the first two are ordered by cost per rejection using
cross multiplication. Comparing all three choices of last test covers all six
orders. The sample records one pass bit per byte. Bitwise intersection gives
joint pass counts without assuming independent outcomes. Two observations
worth of prior weight, spread uniformly over all eight truth patterns, add one
marginal rejection and 1.5 joint rejections. The code doubles these counts to
keep the arithmetic integral.

## Keeping setup small

* Below eight rows the input order runs directly. Otherwise the first row
  gauges cost. Below 224 rows two fast tests with a rejection can end the
  pilot immediately. A one-row ranking uses estimated rejection rates of
  three quarters for a failure and one quarter for a pass.
* A large timing spread also favors the one-row ranking. When only the last
  test looks especially expensive and there are at least 512 rows, the pilot
  can refine the first pair and run the last test only on their survivors.
* The longer pilot takes the next few positions or, from 1,536 rows, two
  windows near the quarter points. It uses at most 32 additional positions.
  The scan skips the windows and inserts their saved matches in place.

One fixed chain of nested filters processes the remaining rows. Each predicate
slot runs at most once per position. Every accepted row passed all three tests
and every rejected row has an observed failure. The algorithm uses linear
time in the number of rows for bounded predicate costs and constant extra
space beyond the result. No learning persists across calls.

## Limits and verification

Timing noise, skewed samples, changing selectivity and row-dependent costs can
mislead the pilot. Thresholds are heuristics. A good fixed order can win,
especially on cheap tests, short batches or when almost every row passes.
A single unnecessary expensive probe can dominate the entire batch.

Run `python3 -B check.py` with Python 3.10 or later. Only the standard library
is required. Checks cover opaque rows and predicates, repeated references,
changing predicates, size boundaries, timed branches, call counts and false
witnesses. A separate enumeration compares the full scoring rule with all six
orders for every three-row truth pattern under five different cost vectors.
