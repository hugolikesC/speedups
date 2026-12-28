# Reuse by certified parameter intervals

Each job has one immutable dataset and an ordered stream of nonnegative
integer parameters. A solve can also return a closed interval containing
the current parameter and proving the **entire ordered answer** stays
constant. A later parameter in that interval needs no new solve, even
on its first occurrence. The proof is application-specific. The two-slot
reuse policy is shared by every job.

Run `python3 -B check.py` here with Python 3.10 or newer. The standalone
`trial.py` exposes `cases(seed)`, `label()`, `direct(payload)`,
`strong(payload)` and `optimized(payload)`.

```python
from trial import direct, strong, optimized

job = ("wrap", (3, 2, 4, 1), (5, 7, 4, 5))
expected = ((2, 4), (2, 4), (1, 2, 3, 4), (2, 4))
assert direct(job) == strong(job) == optimized(job) == expected
```

At width 5 both lines occupy 5 units. The first line would need 9
units to accommodate the next token. The same line ends are therefore
valid from 5 through 8.

## Contracts and controls

Each payload is `(operation, data, queries)`. All answers are tuples
in query order. Parameters range from zero through 2**256 - 1.

* `wrap` takes positive token advances including spacing. Greedy lines
  contain at least one token, even if oversized. Return exclusive line
  ends. Direct scans the tokens. Strong indexes prefix sums, finds each
  break by binary search and memoizes exact widths. The certificate
  intersects minimum widths of multi-token lines and widths just below
  the next possible inclusion at each break.
* `route` takes an ordered adjacency tuple for each vertex of a nonempty
  directed graph. Edges are (destination, nonnegative fee). Return the
  minimum-hop path from 0 to the last vertex using fees at most the
  limit. Breadth-first discovery in adjacency order resolves ties.
  Return () if unreachable. Strong memoizes by the rank of the limit
  among distinct edge fees, which identifies the whole enabled graph.
  A chosen path remains first as the limit falls to its largest fee.
  For parallel edges the proof keeps the first eligible one per hop.
  Deleting competing edges cannot introduce a better path or earlier
  tie. Unreachability persists down to zero. This one-sided interval
  favors decreasing limits.
* `sensor` takes signed readings. Keep index zero when present, then
  keep each sample whose distance from the last kept reading strictly
  exceeds the threshold. Return all kept indices. Direct compares
  against a moving pair of limits. Strong also memoizes exact queries.
  The largest skipped distance and one less than the smallest kept
  distance bracket all decisions. Induction preserves each reference
  reading.
* `asof` counts sorted revision timestamps at or before each query.
  Equal timestamps count separately. Direct and strong use binary
  search, with strong mapping the bound search over the batch. The
  neighboring timestamps give the interval. Scattered lookups test
  overhead when the plain operation is already cheap.

## Cost and limits

The last successful interval is protected. A hit on the trial interval
promotes it. A miss learns a new trial. After four consecutive learning
misses, the next 28 misses use the ordinary solver. Either interval can
still hit and resume learning immediately. No future parameter is read
to make a decision. In any run of L misses there are at most
`4 * (L // 32) + min(4, L % 32)` proof attempts. Data changes require a
new job.

There are at most two interval checks per query and one actual solve on a
miss. A hit appends one immutable result reference. A miss adds one pass
over line ends, a scan of outgoing edges along the chosen path, distance
bounds during the sensor scan, or two timestamp boundary reads. Layout
builds a linear prefix index per job. Route search uses linear graph
work in the worst case. Strong additionally sorts the distinct fees.
The optimized policy retains two intervals and their answers, plus the
solver's ordinary storage and required output. Strong memoization stores
one entry per distinct key for the first three applications. All paths
materialize the outer tuple. Reuse can lose when parameters cross many
boundaries, move the wrong way, or when proof construction exceeds
the work avoided.
The pause can miss a new stable region. No bound on elapsed savings is
assumed.
