# Reuse decisions across a batch of scalar limits

When an entire batch is available, sort its distinct limits and carry work
from one answer to the next. In a greedy scan, moving downward lets every
old rejection stand until the first lost acceptance. In a graph search,
keep a path improvement only if it reaches a vertex for some requested
limit that was still waiting. Both rules discard decisions that cannot
affect the batch.

`improved(payload)` takes the same fixed data and request tuple as the
direct solver. A local dictionary maps each distinct limit to an immutable
answer. A final lookup per original request restores order and multiplicity.
There is no state between calls. One distinct limit uses a direct scan or
breadth-first search. This is an offline method. A caller needing an answer
before providing the next limit would need a different interface or smaller
batches.

## Greedy decisions under decreasing limits

For jobs costing 5, 8 and 3, a budget of 13 pays for jobs 0 and 1. The
cumulative totals are 5 and 13. At 12, binary search keeps job 0, drops job
1 and resumes with job 2. The totals now read 5 and 8. Every budget from 12
down to 8 shares the answer (0, 2). At 7 the second admission fails.

The argument starts from the unconstrained plan. Given an old plan, any
earlier decision that rejected a job still rejects it under a smaller
budget if all previous decisions remain unchanged. The spend before that
job is identical. By induction the first cumulative total above the new
budget identifies the first changed decision. All earlier admissions fit.
Remove that job and everything after it, then solve only the rest. A
rejection can jump to the next strictly cheaper job since all intervening
costs also exceed the remaining budget. A suffix minimum can terminate the
scan. Jobs in the initial prefix affordable at the smallest budget need
no jump links.

For wrapping, record after each row the largest width of any multi-item
row so far. A mandatory singleton needs no minimum width. These running
maxima are sorted. The first value above the new limit marks the first
row that must split. All earlier rows still fit, and their excluded next
items still fail. Keep their ends and use binary searches on prefix sums
to rebuild from that split onward. Equality preserves a row or admission.

Both scans use positive integer units. Fractional totals take the direct
scan per distinct limit to preserve the arithmetic order. Changing the
input sequence during a sweep would invalidate the prefix argument.

## Paths under a per-edge delay limit

At each hop depth, the limits that can reach a given vertex form a suffix
of the sorted requests. Record the largest limit still unable to reach it,
or −1 if all can. Start at vertex zero with the smallest requested limit.
Extending a path takes the maximum of its required limit and the next
edge delay. A proposal above the largest unserved limit contributes
nothing. Keep the smallest qualifying proposal per destination for the
whole layer, including parallel edges and ties.

After that layer, binary search finds the first requested limit served by
the proposal. The previous requested limit becomes the new upper bound on
unserved requests. For example, with limits 2, 10 and 20, a path requiring
9 leaves only 2 waiting. A longer path requiring 4 adds no reachable
request. Its extensions also add nothing because every request allowing
that path could already extend the shorter one over the same edges.

This proves by induction that expanding only newly served vertices covers
every shortest path. Cycles can be removed, so at most V − 1 layers suffice
for V vertices. Record the new hop counts by first served limit. The
smallest limit gets a base distance vector. Applying the other changes in
ascending limit order replaces long paths with shorter ones, with all
simultaneous changes applied before freezing each tuple. Unreachable
vertices stay at −1.

## Relation to the controls

The comparison recorder certifies a complete trace in both directions.
The indexed solver supplies prefix searches and next-cheaper links.
The independent competitor combines row intervals, one recent admission
plan per first rejection, and a bottleneck search over all thresholds for
small graphs. The batch method uses those established tools. Its extra
steps are retaining the valid prefix across answer changes and pruning
the bottleneck search at gaps between requested limits. These steps use
domain structure. A general comparison recorder alone cannot infer them.

A separate application is generating image previews at several error
tolerances. Suppose a tile splits when its fixed approximation error
exceeds the tolerance. In descending tolerance order, existing splits
persist. Keeping leaves ordered by error lets the renderer subdivide
only newly failing leaves. This requires errors independent of other
tiles and a fixed subdivision rule.

## Work and limits

For Q requests and D distinct limits, allow expected O(Q) dictionary work,
O(D log D) sorting, O(D) table space and Q returned references. Hash
collisions can increase the lookup cost. Let P count slots in the retained
inner tuples. Constructing those tuples costs O(P) time and space.

* For n items, R plan repairs and L rebuilt rows, wrapping adds
  O(n + (R + L) log(n + 1)) work. Admission adds O(n + R log(n + 1) + J)
  for J suffix probes. Next-cheaper links take linear setup by the
  monotone stack argument. Each bypassed link leaves the active chain.
  Deleted entries in either scan were created at setup or on an earlier
  repair. Both scans use O(n) working space beyond the batch and replies.
* For E edges and H equal to the smaller of D and V − 1, a vertex can
  reach new requests at most H times after depth zero. Allow O(V + E H)
  search work and O(C log(D + 1)) event processing for C such vertex
  improvements. Working storage adds O(V + C + D). With all thresholds
  requested, the extra searches can cost more than the full envelope.

The checks below derive selected loop counts from complete replies. Each
row compares the independent competitor with the batch method. These
counts exclude sorting, setup, rejection tests outside the counted loop,
tuple construction and final lookups. They do not predict elapsed time.

| Seed | Application | Requests | Distinct limits | Unit | Competitor | Batch |
| --- | --- | ---: | ---: | --- | ---: | ---: |
| 1 | Wrapping | 256 | 184 | Row-end searches | 74 | 66 |
| 2 | Wrapping | 256 | 186 | Row-end searches | 75 | 68 |
| 1 | Nearby budgets | 256 | 199 | Suffix admissions | 158 | 22 |
| 2 | Nearby budgets | 256 | 189 | Suffix admissions | 177 | 20 |
| 1 | Scattered budgets | 224 | 224 | Suffix admissions | 358 | 154 |
| 2 | Scattered budgets | 224 | 224 | Suffix admissions | 219 | 85 |
| 1 | Transit | 128 | 93 | Edge visits | 368 | 248 |
| 2 | Transit | 128 | 92 | Edge visits | 456 | 320 |

For these wrapping cases the competitor stores every encountered plan.
Count its rows once per plan. For jobs count its admitted tail on each
change within a first-rejection bucket. Batch counts follow from the
common prefix of consecutive plans in descending order, starting from the
unconstrained plan. Graph counts sum outgoing degrees for each distinct
finite distance below V − 1, using all delay thresholds for the full
envelope and only requested limits for the batch. The competitor uses a
different search above 64 vertices.

In a separate check, one job costing 175 precedes 24 jobs costing 7.
For each offset from 0 through 6, request that offset plus every multiple
of 7 from 0 through 168 in order. The first job always fails. The recent
entry for that bucket changes every time. It appends 2,100 tail indices
over 175 requests. Descending repair appends 24, then only shortens the
plan. The replies retain 2,100 and 300 inner tuple slots respectively,
plus 175 outer references each.

There are also weak cases. A different first row on every change leaves
no prefix to save. In a complete forward graph of 24 vertices with edge
delay twice the index gap, requesting every delay threshold gives both
envelope searches 1,194 edge visits. Restricting requests to 0, 1, 48 and
49 gives the batch search 276 visits. A simple search per enabled-edge
rank can also be competitive there. Short batches, inexpensive scans and
already effective online intervals can all favor the controls.

Run `python3 -B check.py` with the inspected original and competitor
modules as its two arguments, in that order. It compares all five methods
on complete results, including exact types, reversed batches, prefixes,
small exhaustive instances and boundary cases.
