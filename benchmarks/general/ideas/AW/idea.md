# One ordered scan for many different limits

A row has a shared cost. Several consumers want the first few acceptable
row IDs, in source order. The useful shortcut is to ask whether **any
consumer still needs to distinguish the possible costs of this row**.
One failed limit can dismiss every stricter consumer for that row.

## Contract

Build `Router(n, cost, bounds)` for one immutable source of `n >= 0` rows.
`cost(i)` returns an integer. The cheaper `bounds(i)` must return inclusive
integers `lo <= cost(i) <= hi`. Both are deterministic, total and free of
observable side effects. A changed source or cost function needs a new router.

`route(requests)` sees one finite sequence of integer pairs `(cap, quota)`
at a time. Quotas are nonnegative. Each answer is the tuple of the first
`quota` indices with `cost(i) <= cap`, stopping at source exhaustion. The
outer tuple preserves request order, duplicates and empty answers. Consumers
need only IDs. A request for exact costs of returned rows would require
additional work.

## Why it works

1. Equal caps share the longest requested prefix. Keep one ticket per
   consumer to recover each shorter prefix. Sort groups by descending cap
   and link them so a filled group can leave in constant time.
2. Read rows in input order while any group remains. Cache each row's
   interval on first use. For a live cap below `lo`, stop processing the row.
   Every later cap is smaller. For a cap at least `hi`, append the row ID.
   Only `lo <= cap < hi` needs an exact evaluation. Replace the cached
   interval with that single value, including for later calls.
3. Remove groups as soon as they fill. Thus each surviving group has seen
   exactly its matching prefix. Reordering the consumers never reorders
   their rows. Between calls the router retains row information only.

There is a limited lower bound. Suppose each unresolved row can independently
take either endpoint and the only further information comes from its exact
callback. If a live cap splits the interval, fix all other costs and change
just this row between endpoints. Its earlier matching count is below quota.
The ID appears in one answer and is absent in the other. An exact algorithm
must resolve this row. The router makes one call per such distinct row over
the stream. Correlated rows, richer metadata or alternative access to the
input invalidate this oracle argument.

## Costs and when to decline

For a batch of Q requests, let D count distinct positive-quota caps, R the
longest prefix actually needed, A the IDs appended across groups, and Z the
IDs returned across all consumers. In the grouped path there are R row
probes and at most R + A eligibility decisions. Each success appends one
ID and each row has at most one failure. With ordinary dictionary costs
and bounded-size integers, the work outside callbacks is
O(Q + D log(D+1) + R + A + Z). There are at most D removals and A <= Z.
Peak temporary space is O(Q + D + A), including tickets, sorting and group
lists. Returned tuples occupy O(Q + Z). Setup starts with empty dictionaries.
Each visited row uses one retained pair, one bound call and at most one
exact refinement. Nothing is indexed ahead of demand.

Against the same grouped scan without bounds, the saved exact work must
pay for all bound calls, extra comparisons and writes. For CSV below,
48 avoided calls cover 3,165 characters, at the price of 64 bound calls,
407 extra eligibility comparisons and 16 extra row writes. These units
have different costs. Against separate cached scans, saved row probes
also need to cover grouping, sorting, links and prefix copies.

The implementation skips grouping for a single request or at most one
source row. Passing `bounds=None` skips certificates if their known cost
or range makes them useless. Dense early hits with many distinct caps
can still make sorting wasteful. Repeated identical caps favor a saved
cursor if the cap set is small. An invalid upper bound of 3 for a true
cost of 4 silently accepts the row at cap 3.

## Reproduction and evidence

Run `python3 -B experiment.py` and `python3 -B check.py` in this directory
with Python 3.10+. The former compares complete nested replies across
five methods. The latter independently checks bounds, ordered output,
stopping positions and exact callback sets, including 5,305 tiny streams.

Each case uses 64 rows and three visible batches of 48 requests. Direct
scans stop at quota. Memo shares exact costs. Cursor shares bounds and
retains a scan position and matching prefix per cap across calls. Sweep
groups without bounds. Both combines grouping and bounds.

| Case | Returned IDs | Exact calls direct / memo / both | Eligibility tests memo / cursor / both | Exact work memo / both |
|---|---:|---:|---:|---:|
| CSV | 569 | 6,286 / 64 / 16 | 6,286 / 1,483 / 579 | 3,424 / 259 characters |
| Radius | 565 | 5,710 / 64 / 12 | 5,710 / 1,399 / 577 | 512 / 96 points |
| Edits | 450 | 6,629 / 64 / 29 | 6,629 / 492 / 310 | 10,560 / 2,830 cells |
| Dense hits | 144 | 144 / 1 / 1 | 144 / 48 / 144 | 1 / 1 constant calls |
| Repeated misses | 0 | 9,216 / 64 / 64 | 9,216 / 64 / 192 | 64 / 64 constant calls |

* CSV export selects ASCII fields under individual byte limits. Quoting
  adds two bytes plus one per embedded quote. Length bounds the quote count.
* Spatial queries select point clouds within a squared radius of the origin.
  Each nonempty cloud belongs to a known grid cell in the first quadrant.
  The near and far corners bound its nearest squared distance. Building
  such metadata by scanning every cloud would change the economics.
* Spelling suggestions filter vocabulary order by edit distance to one
  shared word. Length difference and longer length bound unit-cost edits.
  Work counts interior dynamic-programming cells.

Cursor required the same exact calls as Both. On the first three cases
it retained 143, 144 and 40 IDs across 24, 24 and 8 caps respectively.
Its memory grows with distinct caps. Both paid for 64 bound calls and 192
row probes per case, plus 247, 247 and 38 sort comparisons respectively
in this run. Dense hits added 621 sort comparisons without saving an exact
call over Memo. Repeated misses scanned each batch while Cursor scanned once.

The printout separates callback units, row-cache reads, eligibility tests
and their scalar comparisons, appends, cap lookups, cursor saves, group
creation, sort comparisons, unlinks and retained rows, cursors and IDs.
Cached methods write one row per bound or exact call. Every group gets one
initial link. Counts exclude input synthesis and verification. They imply
no elapsed-time result.

This combines familiar lazy evaluation, interval filtering, shared scans
from multi-query processing, sorted threshold sweeps and early termination.
The contribution here is their precise interaction with changing quotas
and the explicit counterexamples. No priority or novelty claim is made.
