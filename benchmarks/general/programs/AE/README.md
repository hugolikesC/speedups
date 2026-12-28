# Reuse the positions of failed checks

When several conditions can rule out a candidate, a small set of them may
account for most rejections. Try those positions first, testing the **current**
data every time. This works even if individual records have no stable IDs.

Each job is `(kind, rows)`. A row supplies an integer layout class, a query
and a tuple of active constraints. The output is one Boolean per row, in
order. True means all conditions pass, including an empty list. Checks must
be pure and independent of evaluation order. The method cannot promise the
first reason for a rejection or observable callback order.

| Kind | Query | Each active constraint | Acceptance rule |
|---|---|---|---|
| `stock` | Assembly quantity | Stock, reserved units, units per assembly | Demand plus reservations fits in stock |
| `meeting` | Start and end | Booked start and end | Half-open intervals do not overlap |
| `fixture` | Part center x, y and radius | Pin center x, y and radius | Center distance is at least the sum of radii |

Use nonnegative stock quantities and radii and positive-length intervals.

```python
from trial import direct, strong, optimized

parts = ((10, 2, 2), (6, 0, 1))
job = ("stock", ((5, 4, parts), (5, 5, parts), (5, 1, ())))
assert direct(job) == strong(job) == optimized(job) == (True, False, True)
```

Four assemblies need eight units of the first part. Five need ten, but
two of the ten available units are reserved.

## Policies

- `direct` scans in input order with a specialized loop for each application.
- `strong` remembers the last rejection found by a scan for each exact class.
  It probes its offsets from both ends when they name different positions.
- `optimized` uses eight buckets selected by the low three class bits.
  Each holds up to eight positions in insertion order. A new rejection at
  index i in a row of length n records both i and i − n and predicts from
  the nearer end. If a later scan rediscovers one coordinate after the
  prediction missed, it selects that coordinate. A new position in a full
  bucket evicts the oldest.

Both predictors stop only on an actual rejection. After unsuccessful probes
they run a complete ordinary short-circuit scan, which can retest positions.
After 32 consecutive rows without a rejecting probe they process the remaining
stream directly. No prior state survives a call.

## Cases and costs

`cases(seed)` generates 144 rows per job with two interleaved layouts. Each
has 72 base constraints and 0–20 inserted entries. The first three jobs model
a few regularly scarce parts, a narrow meeting window on pooled calendars,
and placements near four central pins. The adverse job uses the same stock
rules with infrequent shortages at scattered positions. No list of likely
failures is supplied to the algorithms.

For R rows and N active entries, worst-case work is O(R + N). The input
already provides the active entries. Filtering a larger catalog would cost
extra. All three build a list of R answers before converting it to a tuple.
The direct loop needs constant working storage beyond result construction.
The strong control stores a pair per encountered class. The bounded policy
uses at most 64 entries. It pays for bucket creation, up to eight probe calls
per row, and a search of up to eight coordinate pairs followed by a list
update when a scan rejects. Switching to direct order copies result references during
tuple concatenation. All methods construct the complete output.

Saved scans must outweigh probe calls and bookkeeping. Rare rejections,
class collisions, changing layouts or many all-pass rows can favor direct
order. A long quiet prefix can also disable prediction before locality begins.

Run `python3 -B check.py` here on CPython 3.10+. The checks compare complete
answers with an independent oracle, including empty rows, touching boundaries,
bucket collisions and reversed streams. The printed counts include all
constraint visits, including speculative probes and any repeated checks.
They exclude bookkeeping and make no timing prediction.
