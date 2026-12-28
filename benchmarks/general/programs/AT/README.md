# Skipping history in sparse snapshots

A long gap between requested snapshots need not be replayed if its final
events determine the state exactly. This works for deterministic updates
that preserve order on a bounded interval. It needs no reset markers,
stored index or guessed starting state.

## Jobs

Each payload is `(kind, initial, size, data, requests)`. Each request is a
tuple of positions in an immutable recording. Position t means after t
events, starting at position zero. Positions may repeat and arrive in any
order. Every method returns the complete tuple of replies in request order
and preserves position order inside each reply. Empty tuples are legal.

| Kind | Input and state | Reply for one request |
| --- | --- | --- |
| `smooth` | Grayscale bytes. The new value is floor((old + pixel) / 2). Size is 255. | Bytes of filtered samples |
| `stock` | Equal-length delivery and sales byte strings. Add, cap at storage size, subtract sales and clamp at zero. | Tuple of stock levels |
| `viewport` | Focus row bytes for a 256-row list. Scroll only as far as needed to reveal that row. Size is the visible height, 1–256. | Tuple of half-open visible ranges |

Use valid positions and integer initial states in [0, 255], [0, size] or
[0, 256 − size], respectively. Storage size is nonnegative. The fourth job
uses the stock rule with nearly balanced flows that preserve past differences.
These are offline queries. All state and indexing are local to one call.

## Method

`direct` builds a dense prefix once. `strong` sorts distinct positions,
sweeps once to the final position and records only requested states.
`optimized` shares this sparse indexing and adds one rule for all jobs.

For a gap of at least 64 events, process just the last 16 twice, once
starting at each extreme of the valid state interval. Each event preserves
order. In particular, moving a viewport to reveal row r clamps its top to
[r − size + 1, r]. The two final values therefore bound every possible
result. If they agree, save that exact snapshot and skip the rest of the
gap. Otherwise advance normally from the preceding exact snapshot. After
two consecutive failed tests, stop probing for the rest of the job.

For example, with capacity 20 and 64 hours of history, a delivery of 20
at hour 49 fills the store regardless of earlier stock. With no later
deliveries and just one sale of 3, both suffix runs finish at 17.
The query `((64, 0, 64),)` with initial stock 4 returns `((17, 4, 17),)`.
A nonmonotone update can map both extremes to the same value while taking
a different value inside the interval, invalidating the test.

## Costs and limits

Let E be the largest requested position or zero. Direct and Strong visit
E events. Every successful test saves at least 32 event visits. Each failure
adds 32. With at most one failure before each success and at most two
trailing failures, Optimized visits at most E + 64 events. This bound
excludes loop setup, comparisons, indexing and copying costs.

For R requested positions across Q requests and D distinct positions,
the sparse methods spend O(Q + R + D log(D+1)) expected work on indexing
and output. They retain O(D) indexed states and temporarily slice up to
one gap of input per stream. Direct stores O(E+1) states. All methods
construct O(Q + R) output. The shortcut helps when long gaps end in
convergent histories. Short gaps, cheap updates and persistent differences
can favor a simple sweep. Stopping probes can miss later opportunities.

Run `python3 -B check.py` with Python 3.10 or later. The checks compare
complete outputs with a separate oracle, test retention and ordering,
and enumerate six-gap success and failure patterns. Counts include both
endpoint passes and any fallback replay. They are work units only.
