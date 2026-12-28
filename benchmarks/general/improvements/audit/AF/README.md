# When a local price curve extends past global feasibility

A route planner can split a journey at compulsory stops and compute
each leg's optimum independently. This saves work when each leg changes
price at only a few loads. A leg can also have many genuine price changes
at loads the entire journey can never carry. In the checked example the
local calculation visits a cubic number of edges while direct evaluation
visits a quadratic number. All answers still agree.

## A two-leg counterexample to the work saving

Ask for loads 1 through m. One leg is a bottleneck with two paths through
different intermediate stops. Their successive capacities are (1, m)
and (m, 1), and all four fees are zero. In topological order the first
intermediate stop precedes the second. Every cut has an edge of capacity
m crossing it, but neither complete path carries more than one unit.

The other leg has two layers of m stops. Entry and exit edges are free
and carry m. Every first-layer stop i connects to every second-layer
stop j. Using zero-based indices, the connecting edge has capacity
`c = 1 + (i + j) % m` and fee `(i + 1) * c`. Each first-layer stop
therefore has exactly one offer of each capacity. At load t its best
suffix uses capacity t and expires immediately above t. Every row needs
another decision at the next load. The cheapest complete journey costs
one at load one and is impossible for all larger requests.

The graph has E = m² + 2m + 4 edges. The improved method visits E edges
looking for cuts. The bottleneck takes seven edge visits over two loads.
The layered leg takes m exit visits, m² entry visits and m³ connecting
edge visits. Its local solver receives the entire set of requests even
when another piece has already established the outage. Placing the
bottleneck first in the graph also puts it last in the reverse processing
order, so forwarding only previously discovered outages cannot fully
resolve this case.

When the bottleneck comes first, direct evaluation visits E edges at
load one and only three at each larger load. It still loops over all
vertices for each request. The original certificate sweep solves just
the first two loads because unreachability persists.

| Bottleneck position | m | Direct | Original sweep | Local curves | With clipping |
| --- | --- | --- | --- | --- | --- |
| First | 8 | 105 | 87 | 675 | 84 |
| First | 16 | 337 | 295 | 4,667 | 292 |
| First | 32 | 1,185 | 1,095 | 34,923 | 1,092 |
| Last | 32 | 34,913 | 2,183 | 34,923 | 1,092 |

The table counts outgoing edges yielded in a separate diagnostic replay
using tuple subclasses for the adjacency rows. It includes cut discovery
and the clipping pass. The counts exclude vertex visits, arithmetic,
sorting, allocation and output construction. They give no timing result.

## Clipping before local work

The demonstration in `clip_route` uses one forward pass in topological
order at the smallest requested load. It carries two independent facts
at each vertex.

* The widest reachable capacity is the maximum over incoming edges of
  the smaller of the predecessor capacity and the edge capacity.
* The cheapest feasible price comes from the minimum sum of predecessor
  price and edge fee. Carry the actual bottleneck of that path, breaking
  price ties in favor of greater capacity.

Every path ends in one of these incoming edges, which proves both
recurrences by induction. At the destination, the chosen cheapest path
remains optimal through its own bottleneck. A better surviving path would
have been cheaper at the smallest load too. No path exists above the
widest capacity. Only requests strictly above the first bound and at or
below the second go to the unchanged local solver. Reconstruction keeps
their input order and multiplicity. Here both bounds are one.

This pass costs linear graph work and three arrays of vertex summaries.
If the cheapest path expires early and almost every request is feasible,
it can add work with little reduction. The same issue can arise when
planning production at increasing throughput. A bottleneck workstation
can exclude high rates before other stages build their detailed cost
curves. That shortcut requires a valid bound on end-to-end throughput.

## Reproduction and scope

Run `audit.py` with the original and improved Python modules as the two
arguments, in that order. Correctness checks use ordinary tuples.
Independent references enumerate complete paths, job subsets and signal
partition masks. They check the direct evaluator, the original sweep,
the improved method and, for routes, the clipping demonstration.

The tests cover 729 four-vertex graphs over three edge choices, job
multisets of up to four jobs from eight choices, all signals of length
zero through six over three levels, and additional edge cases. These
include parallel offers, boundary equality, zero fees, duplicate and
empty requests, signed extremes and sums beyond 64 bits. All 7,810
saved replies across 2,351 batches matched in value, order and exact
type when checked again. These finite checks leave larger graphs and
other combinations of constraints unproved.
