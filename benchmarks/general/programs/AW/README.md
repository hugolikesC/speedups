# Budget queries with changing cutoffs

Run `python3 -B check.py` here with Python 3.10 or later. The check covers
both generated seeds, small exhaustive input families, independent scoring
oracles, reversed requests, zero quotas and empty inputs.

A job is `(kind, rows, requests)`. Rows and requests are immutable tuples.
All requests are visible together. Each integer pair `(cap, quota)` asks
for the first qualifying row IDs in input order, up to a nonnegative quota.
A row qualifies when its cost is at most the cap. IDs start at zero.
The result is a tuple of ID tuples in request order, including repeats.

```python
from trial import optimized

offers = ((7, ((3, 4), (4, 5))), (7, ((4, 4),)), (7, ((7, 9),)))
job = ("packs", offers, ((9, 2), (8, 4), (9, 1), (7, 0)))
assert optimized(job) == ((0, 1), (1,), (0,), ())
```

The first supplier meets demand by combining a three-pack and a four-pack.
The second sells two four-packs for eight. A quota of one at cap nine
still returns the first supplier.

## Costs and certificates

* `packs` rows contain a positive demand and a nonempty tuple of positive
  integer (pack size, price) offers. Unlimited packs may be combined and
  excess units are allowed. Dynamic programming minimizes cost to cover each
  demand. A fractional purchase at the best unit price gives a lower bound
  rounded up to whole currency units. Buying one size exclusively gives
  a feasible upper bound.
* `roads` rows are nonempty rectangular grids of positive integer travel
  times. Pay for every visited cell from top left to bottom right, moving
  right or down. A rolling row computes the cheapest path. Every path
  visits height + width - 1 cells. Either perimeter path gives an upper bound.
* `text` rows contain an integer width of at least 12 and a nonempty
  monospace ASCII description. Words of 1–12 printable nonspace characters
  are separated by one space with no outer whitespace. Greedy wrapping
  keeps words intact. Charge an extra space after each word and give each
  line width + 1 slots. Each nonfinal line leaves at most 12 slots because
  the next word would not fit. These two capacity limits bound line count.
  The adverse job uses short descriptions and large quotas.

## Methods

`direct` computes every cost once and scans for each request. `strong`
groups equal caps at their maximum quota. It checks the first requested
cap at or above a row's lower bound. If that cap reaches the upper bound,
the full set of qualifying caps is already known. Otherwise it computes
the exact cost. Cumulative ID bitmasks supply prefixes in input order.

`optimized` keeps only unfilled groups in descending cap order. For each
row it accepts caps at or above the upper bound and stops at the first
cap below the lower bound. Only an unfilled cap inside the uncertain
interval requires the exact cost, once for that row. A filled group leaves
immediately. A single prefix per cap serves all smaller quotas by slicing.

With Q requests, D distinct active caps, R visited rows, A IDs appended
across groups and Z IDs returned, the optimized method takes expected
O(Q + D log(D+1) + R + A + Z) work outside scoring and bounds. Each
visited row has at most one failed group test. Temporary storage is
O(Q + D + A) plus scoring scratch. The strong index uses up to D+1
masks of N bits for N rows. Python integer operations scale with mask width.

Exact purchase scoring costs O(demand times number of offers), travel
costs O(grid area), and wrapping costs at most linear work in text length.
Bounds cost one pass over offers, one pass over the perimeter, or constant
work for text. Short rows, overlapping bounds and large quotas can leave
little work to skip while still paying to manage groups. The benchmark
makes no assumption about which method wins.
