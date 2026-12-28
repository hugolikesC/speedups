# Updating a report when one integer moves

A preview can change a width, an order size or a clock on every request.
Many rows keep their old answers across several positions. Each row here
can report an interval of positions on which its answer is valid. An
index of interval endpoints lets a short move find affected rows without
checking every row. It works in either direction.

Run `python3 -B check.py` with Python 3.10 or newer. Only the standard
library is needed. The checks compare complete saved answers with
independent formulas, verify both sides of interval boundaries, permute
rewinds and repeats, and exercise the fallback on both sides of its cutoff.

## Example

```python
from trial import direct, strong, optimized

cards = ((80, 10, 8),) + ((1, 0, 8),) * 15
job = ("wrap", cards, (327, 328, 330, 331, 329, 330))
pages = optimized(job)
assert pages == strong(job) == direct(job)
assert tuple(page[0] for page in pages) == (3, 3, 2, 2, 3, 2)
```

The first card holds 80 characters, loses 10 pixels to margins and
uses 8 pixels per character. From 330 through 649 pixels it fits 40
through 79 characters per line, enough for exactly two lines. Crossing
330 in either direction changes its answer. The one-character cards
stay at one line for every width.

## Contract and controls

Each function takes `(operation, rows, positions)` and returns one tuple
of row results per position, in the original order including duplicates.
Inputs are tuples of immutable data. Rows stay fixed and depend only on
the current integer position. The functions process positions online
with fresh local state. Changing a rule requires a new call.

`cases(seed)` makes four jobs, each with 80 rows and 84 requests.
`label()` describes them in the same order.

| Operation | Input row | Result at position x |
|---|---|---|
| `wrap` | Characters, margin, cell width | Lines for a fixed-pitch paragraph at width x, with at least one column |
| `ship` | Units per order, waste per thousand, stock, units per carton, cartons per pallet | Whole pallets for x orders after rounding up gross demand and consuming stock |
| `next` | Sorted tuple of (departure second, platform) pairs | First record departing strictly after second x, or None |
| `audio` | Start in ms, trim in samples, sample rate, speed numerator, speed denominator, sample count | Sample index at millisecond x, rounded down and held at the ends |

Characters, sizes, rates and divisors are positive integers. Stock and
waste are nonnegative. Timetables can be empty and ties retain input
order. The audio stream deliberately moves most active tracks on each
step. It tests the cost of building an index that soon becomes useless.

* `direct` applies the raw formulas, including binary search on the
  timetable records, for every request.
* `strong` compiles constants, extracts timetable search keys, folds
  rounding operations and memoizes the complete result for each
  distinct position. For example, rounding up to whole cartons and
  then to pallets is equivalent to rounding up once by their combined
  capacity. Integer stock can be subtracted before rounding gross demand.
* `optimized` uses the same compilation and exact memo. It adds the same
  endpoint algorithm to all four jobs. Setup, repairs and answer
  construction happen inside the call.

## Why the index works

A row supplies `(value, lo, hi)` at the current position with the promise
that its value holds on `[lo, hi)`. Either end can be unbounded. For an
unclipped quotient `v = (a*x+b)//d` with positive `a,d`, solve
`v*d <= a*x+b < (v+1)*d` for integer x. Clipping extends the extreme
intervals. Wrapping inverts the quotient in the column count and then
converts columns to pixels. Departure records use adjacent schedule times.

Each finite endpoint maps the row number to its opposite endpoint.
All intervals contain the evaluated position. Moving from a to b can
therefore cross at most one stored endpoint per row, always in
`(min(a,b), max(a,b)]`. Crossing a single endpoint suffices even if a
move skips several possible intermediate results. Detach all crossed
buckets first, unlink each old opposite end, and evaluate affected rows
at b. Fresh endpoints can safely reuse a just-crossed key. A memo hit
returns its saved tuple without moving the index. Earlier answers never
share the mutable working list.

## Costs and limits

For n rows the first uncached request uses the fused formulas. A further
miss within `n // 8` positions builds the directory if absent. Longer
jumps discard it and use the fused formulas. With a live directory, a
move of d positions affecting k rows needs d bucket probes and at most
two new links per repaired row. If more than a quarter of rows are
affected, the call switches permanently to fused memoization. These
thresholds are heuristics. Repeated pairs of local moves and large
jumps can pay construction costs repeatedly.

There are at most 2n active links. Compiled data also includes timetable
keys and record references. The memo holds one reference per distinct
position. Each new vector copies n references, even for one changed row.
The output retains every requested vector. Binary searches cost logarithmic
work in a service's length. The printed counts separate row evaluations,
full passes, directory builds, repairs, endpoint insertions and answer
slots. A row evaluation that also derives bounds carries extra arithmetic.
These counts cannot by themselves predict elapsed time.
