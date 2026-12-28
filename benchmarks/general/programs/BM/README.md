# Reusing a scan across nearby settings

A computation can make the same decisions for many different parameter
values. This trial records the interval that proves a complete ordered
answer is still valid. The three applications use the same recorder, online
interval index and fallback rule.

## Jobs and results

Each payload is `(operation, data, settings)`, with immutable tuples for data
and settings. Each setting independently queries the same ordered data.
The result tuple has one answer per setting in input order, including repeats.

- **wrap** packs positive token advances into a column of the given width.
  Each line takes the longest fitting prefix, with an oversized token alone.
  Return all exclusive line ends. The examples use 1/64 pixel units.
- **admit** considers jobs in input order. A job `(duration, deadline)` runs
  immediately if it can finish by its deadline, otherwise it is skipped.
  The clock starts at the requested delay. Return the accepted zero-based
  indices paired with their completion offsets from that start. Durations
  are positive. The examples use microseconds.
- **route** keeps both endpoints of an ordered path and each interior point
  at least the specified Euclidean distance from the last retained point.
  Return the retained coordinate pairs in order. Empty and single-point paths
  pass through. The examples use millimeters and integral coordinates.

The first three jobs revisit a few neighborhoods with small adjustments
and some exact repeats. The adverse job sweeps widely separated delays.
All settings are nonnegative integers of at most 256 bits.

## Example

```python
from trial import optimized

job = ("wrap", (5, 3, 6), (8, 10, 7, 8))
assert optimized(job) == ((2, 3), (2, 3), (1, 2, 3), (2, 3))
```

At width 8 the second token fits and the third starts a new line. The two
tests certify every integer width from 8 through 13. Width 10 can reuse
the first tuple. Width 7 requires another scan.

## Method and costs

The direct solver scans for each setting. The stronger control memoizes
exact settings. It also jumps between line ends using prefix sums and binary
search, and precomputes latest start times for feasible jobs. All methods
square route radii once per job to keep distance tests exact.

On a miss, the optimized solver runs the ordinary scan with an object that
records comparisons of the parameter against integer cutoffs. Each outcome
of `x < c` or `x <= c` tightens one end of a half-open interval. For example,
failure of the latter test gives a lower bound of `c + 1`. The cutoffs may
depend on previous decisions. Every parameter inside the intersection
repeats those decisions by induction, so it yields the same answer. Distinct
decision paths give disjoint intervals. A predecessor search followed by
an upper-bound check suffices. The proof requires fixed data and parameter
use confined to those comparisons. A result that directly embeds the raw
parameter would need separate assembly.

With N records and Q settings, direct scans cost O(NQ). Exact memoization
scans once per distinct setting. The wrapping control spends O(N) on prefix
sums and O(log N) per reported line. With B stored intervals a hit costs
O(log(B+1)) and a miss adds O(N) instrumented work and O(B) list insertion.
After six consecutive misses or 16 stored intervals, the next miss sends
the remaining settings to the stronger control. This can miss a later
period of reuse. On widely separated settings the initial discovery work
can be pure overhead.

Each call includes input preparation, cache construction and tuple assembly.
Immutable answers can be shared. The interval index retains at most 16 answers,
plus any exact memo built on fallback. Space includes O(Q) output references,
O(N) possible preprocessing and the distinct answer tuples. No cache survives
the call. Costs assume bounded arithmetic and ordinary dictionary operations.

Run `python3 -B check.py` here with CPython 3.10 or later for both seeds,
independent reference checks, boundary tests and retained answers.
