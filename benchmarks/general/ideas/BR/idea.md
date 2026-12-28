# Share scans across a queue of sliding windows

A queue of 33 image bands can ask for 3,784,704 pixel inspections on a
131,072-pixel image. A single pass over the requested span suffices for all
33 counts. The trade is 32 extra calls to the counting primitive and 98
integer additions or subtractions, plus iterator setup and traversal.

## Contract

`queued(score, key, cuts, width, budget)` returns a fresh list. Given
nondecreasing valid boundaries `x[0..n]` in a tuple or increasing range,
and a width `w` of 1 through n bins, reply i is exactly
`score(key, x[i], x[i+w])` for i from 0 through n−w in order. Equal
boundaries, duplicate queries, empty bins and nonzero origins are legal.
This is a queue already specified by its bin edges. Producing those edges
from raw events would cost a pass over the events and O(n) stored offsets
for irregular bins. Both methods take the same edges. Neither sorts queries.

The score must be a pure, total, integer-valued function on half-open
intervals of a fixed snapshot. It must add across every interior cut and be
zero on empty intervals. Consumers observe every result value and its
position. They cannot observe callback execution, object identity or
intervening writes. Flush before changes of snapshot or key. This handles
queued work only. It cannot defer an answer needed to create the next query.

Three uses of the bound native `count` method are newline totals across
overlapping log chunks, background pixel counts in adjacent horizontal
bands of a flat grayscale image, and alarm counts in moving time windows
with irregular sampling. In the last case each boundary is a sample offset
for a time bin. The same API accepts signed additive scores.

## How the queue saves work

Let q = n−w+1 be the reply count and r = min(w,q). Starts use indices
0 through q−1. Ends use w through n. When w > q, discard every boundary
strictly between the last start and first end. The common middle then
needs only **one** score call, regardless of w. Construct this sequence
with iterators and a tail slice, avoiding a walk across the discarded bins.

The resulting sequence has p = q+r−1 gaps, at most 2q−1. Every start i
still has its matching end exactly r positions later. Map the score over
adjacent boundaries. Accumulate those results from zero. Two iterators
over that prefix stream, staggered by r, give prefix[i+r] − prefix[i].
Additivity cancels the common prefix. Every original window, including an
empty one, has its own output slot.

The baseline uses a bound method and `map` too. Neither path runs a
Python loop per answer when the score is a built-in. Both write q output
references. The direct path makes q calls and slices q end references for
a tuple, or builds a constant-size range. The merged path supplies 2p
interval endpoints, makes p calls, adds p times and subtracts q times.
The leading iterator consumes p+1 prefixes including the initial zero,
the lagging one consumes q. The logical backlog peaks at r+1 prefixes,
plus iterator block storage. Only wide queues need a tail slice of q
references for tuple cuts. Total auxiliary space is O(r) for merging.
There is no retained index, cache update or scan of individual data in
Python. Arithmetic assumes machine-sized values for the work model.
Python integers preserve exactness when larger values increase the cost.

## Choosing a path for cheap loops

With `budget=None` or one answer, use direct evaluation. If both the
first and last starts coincide and both ends coincide, monotonicity makes
all requests identical. Evaluate once and repeat the immutable answer q
times. Otherwise disjoint bins go direct. The remaining choice takes
constant work, including at most two interior span measurements.

Let L = x[n]−x[0]. The direct total D sums the lengths of all q windows.
Cancel common endpoints in the sums of ends and starts. This leaves the
last r boundaries minus the first r, summed separately. Hence the
redundant scan length R = D−L is

    R = sum(x[n-j] - x[j] for j in 1..r-1).

For uniform step g, R = (w−1)(q−1)g exactly. On irregular bins the terms
decrease. For any j, j times term j lower-bounds R. Take the larger
bound at j = r−1 and j = floor(r/2). Admit merging only if this estimate
exceeds q times the caller's nonnegative budget B in input units per
answer. There is no preliminary pass over the queue.

For a primitive costing a per call plus c per scanned unit, merging
breaks even when cR equals a(r−1) plus the difference in overhead between
paths, including the decision, iterator work, arithmetic and allocation.
The caller can set B to cover that extra work divided by cq. Faster
built-in scans increase the required saving. For an already indexed O(1)
query, disable merging. A declined queue still pays for dispatch.

For regular bins the smallest accepted integer step is
`floor(B*q / ((w-1)*(q-1))) + 1` for w,q > 1. With 64 bins, width 2,
and an illustrative B of 256, 260 saves 16,120 units and 261 saves
16,182 against a threshold of 16,128. Only the latter merges. This
crossover is a policy calculation. A runtime crossover needs platform
costs. No timing was performed.

## Evidence and limitations

Run `python3 -B experiment.py` and `python3 -B check.py` with CPython 3.10
or later. The metered runs count actual calls and requested interval
lengths. These are logical input units, independent of hardware vector
width. The unwrapped built-in also runs and all replies are compared.

| Queue | Replies | Direct calls / units | Selected calls / units |
| --- | ---: | ---: | ---: |
| Log chunks | 129 | 129 / 6,340,608 | 160 / 245,760 |
| Image bands | 33 | 33 / 3,784,704 | 65 / 131,072 |
| Alarm bins | 109 | 109 / 121,547 | 128 / 7,275 |
| One-byte steps | 63 | 63 / 126 | 63 / 126 |
| Identical one-byte windows | 32 | 32 / 32 | 1 / 1 |

For one-byte steps, forcing a merge saves only 62 bytes while adding one
call and 127 arithmetic operations. The conservative test can also miss
useful work. With two zero cuts then 127 cuts at 65,536 and width 16,
both sampled spans vanish despite 65,536 redundant bytes. A two-byte
marker breaks additivity. Counting `aa` in the two length-two windows of
`aaa` gives [1, 1], while counting each byte in isolation gives [0, 0]
after merging. Use the direct path for such markers or rounded arithmetic.

This builds on familiar prefix sums, sliding windows, shared scans in
batch query processing and Python iterator composition. The combination
uses the endpoints already present in the queue to limit gap calls and
decide whether to share the scan. No novelty claim is made.
