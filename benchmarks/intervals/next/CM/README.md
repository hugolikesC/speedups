# Share a cycle across starting states

At a fixed position each incoming state has one successor and one ordered
contribution. Following successors eventually enters a cycle. A cycle with
many possible starting points can use a single table of powers if every
walk reaches the same designated state before using those powers.

`make(base, items, scan, join, identity, width=128, states=1)` accepts the
last two options as keywords. It delegates ordinary ranges and storage to
the supplied interval class. A new edge comes from a singleton query at
the original position. The repeat engine uses only positions, counts and
integer states as keys. It assumes valid calls, immutable values, pure
scans obeying the split law and associative joins with a two-sided identity.

## Constructing a route

Follow at most the requested number of edges, stopping at a known route
or the first repeated state. Choose that repeated state as the cycle
origin. Record forward prefixes from it, including their ending states.
Walk the discovered path backwards, prepending contributions to obtain
each state's distance and ordered result up to the origin. Restart this
backward fold at the origin itself. A later path joining the same component
can extend the existing routes.

For example, on a cycle A → B → C → A with edge contributions a, b, c,
eight steps from C give c, then two copies of abc, then a. The final
state is B. The leading c is essential when joins depend on order.

For a distance d to the origin, period p and count n at least d, divide
n − d by p. Join the route, the quotient's number of whole laps and the
prefix for the remainder in that order. The prefix supplies the final
state. Each lap restores the origin, so all rotations can reuse the same
lap powers without commuting any operands.

Whole-lap counts split into at most eight aligned base-256 digits. Build
one-bit powers by squaring and composite digits by splitting off a set
bit. Cache only requested powers, their dependencies and complete replies.
Once the required digits are present, a new quotient takes at most seven
joins plus up to two more for the route and final prefix.

## Partial walks and lifetime

If a walk of at least eight steps ends without finding a cycle or route,
keep one temporary origin halfway along it. Store suffixes leading to it
and extend its forward prefixes on demand up to the original walk length.
Nearby starts can reach the same origin from either direction of request
order. Both parts are actual traversals. No repetition is presumed.
A short walk that cannot use an origin folds its edges directly.

With S states, a cold repeat uses at most min(n, S) singleton scans and
O(min(n, S) + log(n + 1)) graph and join work under ordinary dictionary
costs. Repeated exact requests use a lookup. An edit discards all repeat
data at every named position, including redundant writes. Clearing drops
both caches and keeps the current items. The extra repeat cache counts
edges, routes, prefixes, powers and replies. Above max(16,384, 4S + 256)
entries it releases all repeat data at the end of the call. A call can
temporarily add O(S + log(n + 1)) entries. Release costs, the base cache
and the actual sizes and costs of contributions are additional.

## Differential checks

Run `python3 -B check.py /path/to/interval.py` with the reviewed base module.
Checks include opaque values, ordered affine maps, offsets, interleaved
instances, saved replies, edits, empty ranges and large counts.

The diagnostic adds the current state plus one, then advances modulo 127.
The maximum count is 2⁶³ − 1. The variable count is 10¹⁴ plus 271 times
the starting state. Each row starts fresh. Both evaluators scanned 127
singletons in each row.

| Counts and start order | Requests | Base joins | Candidate joins |
|---|---:|---:|---:|
| Maximum count from zero | 1 | 7,294 | 315 |
| Maximum count from every state | 127 | 15,748 | 574 |
| Different long counts | 127 | 8,758 | 1,242 |
| 67 steps, consecutive starts | 127 | 1,016 | 507 |
| 67 steps, reverse order | 127 | 1,016 | 507 |
| 67 steps, starts spaced by 61 modulo 127 | 127 | 1,016 | 8,382 |

Scattered short walks repeatedly replace the temporary origin. Even a
known cycle may require a linear partial walk if the request stops before
its origin. Frequent edits and cache flushes can erase reuse. Counts omit
dictionary operations, allocations, dispatch and cleanup. The array path
itself has no new optimization.
