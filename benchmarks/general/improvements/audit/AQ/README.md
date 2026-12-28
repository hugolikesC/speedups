# Stable routes can still require a new search and path copy at every limit

The rollback solver passed 2,614 jobs. The main limitation appeared in a route sweep with only two distinct answers. As more edges became eligible, the search repeatedly invalidated its own history even though the newly reachable branches could not finish the trip.

## A family with quadratic work

Travel along P free edges to a junction. The junction offers m branches in order, with entry fees 1 through m. Each has a final edge to the destination costing m + 1. The last alternative at the junction is free for both hops. Raise the limit from zero through m + 1 in unit steps.

The free alternative wins until the last query. Then all paths tie in hop count and adjacency order selects the first branch. Every branch can eventually reach the goal, so removing structurally unreachable vertices would make no difference.

Rollback retains the free prefix. At limit zero it reads P + m + 2 edges. At each limit t from 1 through m it resumes at branch t, reads the remaining m − t + 2 junction edges, examines t expensive exits and takes the free exit. The last query resumes at the first branch's exit. This totals P + (m + 1)(m + 3) edge reads. The solver also reconstructs m + 2 immutable paths of P + 3 vertices each. With P equal to m, both costs are quadratic even though all except the last path have identical values.

## Require a feasible exit before entering a branch

The audit includes a small transformation called `require_exit`. For each vertex find its cheapest outgoing fee. Give the goal a bound of zero and any other vertex with no exit a bound above all legal queries. Raise the fee on every incoming edge to at least the destination vertex's bound. Use the original row order.

Every complete feasible route survives. On entering a nonterminal vertex a route takes another edge, whose fee is at least the bound and at most the limit. Conversely, raising fees cannot create a new feasible route. The set of complete paths and the order used to break ties are therefore unchanged. The same rule works for a production workflow where every intermediate stage must have an eligible follow-up action under the same per-action limit.

All m branches in this family now require m + 1 to enter. Only the first and last limits cause searches. Preparing the graph takes two scans of P + 2m + 2 edges. Searching takes P + 2m + 4 edge reads. The new graph and vertex bounds need linear space. The outer reply still contains one reference per query.

## Diagnostic replay

These counts use P and m equal to 128. Tuple subclasses count both indexed and iterated edge reads in a separate replay. Path entries count vertex slots in distinct answer tuple objects retained by the reply. The counts exclude queue operations, directory searches, allocations and arithmetic. They give no elapsed time estimate.

| Input | Method | Setup reads | Search reads | Total reads | Path entries |
| --- | --- | ---: | ---: | ---: | ---: |
| Rising limits | Direct | 0 | 41,796 | 41,796 | 17,030 |
| Rising limits | Rollback | 0 | 17,027 | 17,027 | 17,030 |
| Rising limits | Exit bound and rollback | 772 | 388 | 1,160 | 262 |
| Free return arcs | Rollback | 0 | 25,283 | 25,283 | 17,030 |
| Free return arcs | Exit bound and rollback | 1,028 | 25,283 | 26,311 | 17,030 |
| One query | Rollback | 0 | 258 | 258 | 131 |
| One query | Exit bound and rollback | 772 | 258 | 1,030 | 131 |

Adding a free return from each branch to the origin defeats the local bound. Those arcs lead to an already visited vertex. Both the search and the retained answers now cost as much as before preprocessing, and setup adds a loss. A stronger option for repeated queries is a reverse search computing the minimum possible maximum fee along a path to the goal from every vertex. That bound accounts for dead ends and cycles at the cost of a reverse index and additional search work. A single cheap query can favor the original traversal.

## Correctness checks

Run `audit.py` with the original module and then the proposed module as the two arguments. The main checks use ordinary tuples. A separate route oracle relaxes distances backwards and selects the first admissible edge decreasing the remaining distance by one. This gives the adjacency order of shortest paths independently of the discovery queue. The other references sum candidate lines, compare readings with the last retained value and count qualifying timestamps directly.

The checks exhaust ordered rows of up to two arcs on three vertices with binary fees and vary parallel arcs, cycles and ties on four vertices. Other jobs include exhaustive short sequences, repeated timestamps, empty queries, maximum legal parameters, oversized values and reordered sweeps crossing directory merges. Every full reply and its types are checked, including the transformed graph on every route job. The audit rechecks 71 saved replies after later calls. Passing these cases leaves larger and differently structured inputs unproved.
