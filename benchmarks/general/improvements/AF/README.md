# Adding local changes in an optimal value across a batch

A global answer can change at every query even when most of the underlying decisions stay fixed. Look for boundaries where every feasible plan separates into independent pieces. Solve each piece at its own breakpoints and add the changes in value. This avoids building one answer per piece per query.

For example, a shipment must pass through two hubs in succession. The first leg costs 5 through load 4 and 8 above it. The second costs 2 through load 7 and 6 above it. Start at 7 and add 3 just above 4 and 4 just above 7. The requests `(8, 4, 7, 4)` return `(14, 7, 10, 7)`. A local price change only requires a new decision on that leg.

## Why the combination works

Suppose that for every requested setting, a feasible plan restricts to feasible local plans and **any** choice of feasible local plans can be joined. If costs add, every global plan costs at least the sum of the local minima. Joining local minimizers attains this bound. The same reasoning with inequalities reversed proves the maximum case. One impossible route leg makes the route impossible.

The implementation uses the original **optimal plan certificate** within each piece. Tightening a constraint removes feasible plans and leaves the cost of surviving plans unchanged. An optimal plan stays optimal until it becomes infeasible. A tie may give several valid bounds. Even a short bound is sound.

For routes and schedules, a local change after bound b is recorded against the largest requested setting at or below b. Both bounds split the requested settings identically. Changes that land at the same key are summed. One prefix sum reconstructs the values, truncated at the first route failure. Bisection at each original query preserves equality, duplicates and order. A single piece skips the merge. Each call owns all data structures.

## Finding independent decisions

* **Freight.** Ignore edges below the smallest requested load. Scan the topologically ordered vertices, tracking the farthest destination of any edge seen. If this destination is the next vertex, no edge can skip that vertex. Every complete path must visit it. If no edge crosses a cut, every query is unreachable. Within a piece a reverse shortest path calculation keeps a fee and bottleneck at each vertex. A still feasible optimal suffix needs no edge scan. Equal prices favor higher capacity. For parallel offers between consecutive compulsory vertices, group by capacity class and retain only decreasing prices as capacity requirements fall. This uses the rival's **Pareto dominance** rule locally.
* **Turnaround.** Sort jobs by start. Cut before any job whose start is at least the largest requested turnaround after every earlier finish. Across such a cut every pair of local schedules joins safely. A single job contributes its pay. For two jobs their gap decides between taking both and taking the better one. Larger pieces use suffix dynamic programming. Skip the current job or take it and use the first compatible suffix found by bisection. Store the actual first start and minimum separation of the winning schedule. A surviving suffix needs no bisection. On a revenue tie, longer separation can extend a certificate. This tie rule need not maximize coverage after prepending another job.
* **Signals.** Work from larger tolerances to smaller ones. A jump between consecutive samples exceeding the current tolerance forces a cut forever after. Greedily extend each segment as far as possible. This is optimal because trimming the covered prefix from an optimal partition leaves valid segments and removes at least one. Track the widest segment separately on each side of forced cuts. Revisit only a child whose width exceeds a remaining tolerance. A pair needs just one width. If every possible merge is an isolated pair at the largest tolerance, the rival's **disjoint pair** shortcut applies immediately.

For a signal block, suppose the current plan uses c segments with widest range w. At the largest requested tolerance below w, let the new count be d, adding across any newly compulsory cuts. Record d − c copies of w. They each add one segment exactly for requests below w. No intermediate request was skipped without a certificate. The children now start from counts summing to d, so later changes telescope. The total number of recorded increases is bounded by the sample count. Equal tolerances never cross a width event.

## Work and comparison

The following are counts derived from the loops for the checked families with 32 pieces and 33 distinct queries. Every adjacent query changes the global answer. The original certificate sweep therefore solves the full problem 33 times. The rival propagates route labels, sweeps job starts and finishes or scans the signal. The columns describe different operations and do not predict elapsed time.

| Input | Original sweep | Independent rival | Local calculation |
| --- | ---: | ---: | --- |
| Parallel links | 2,112 edge visits | 560 label extensions | 64 edges to find cuts, 64 offers classified |
| Direct links with two-leg alternatives | 3,168 edge visits | 1,088 label extensions | 96 edges to find cuts, 160 edge visits in local solves |
| Separate job pairs | 2,112 job visits | 2,112 starts plus finish advances | 64 jobs to find cuts, 32 pair decisions |
| Separated signal triples | 3,168 sample visits | 3,168 sample visits after two pair tests | 192 sample visits after two pair tests |

At stage i, numbered from 1 to m, the cheap link carries i and costs one. The other carries m + 1 and costs two. The rival has m − i + 1 suffix labels beyond that stage. The cheap link extends one, and each edge on the alternative extends all of them. For the two-leg alternative, the local solver checks two vertices twice and reuses the intermediate vertex on the second solve. The job pairs have gaps 1 through m. Signal triple i rises by i then falls back, with jumps between triples larger than m. Each triple splits into three at its first test below i.

Setup and output matter. The method sorts the 33 requests in these families. Scheduling also sorts 64 jobs and initializes the start and suffix arrays. Parallel offers take 64 capacity bisections and 32 small sorts. The two-leg and job examples each make 32 local threshold jumps or classifications. Each route or job example combines 32 changes, sorts the keys and integrates them. The signal makes 32 local jumps and sorts 64 unit increases. All four perform 33 output lookups. For growing m these examples take O(m log m) work including construction and output. Both comparison methods have quadratic work or more on these families.

For q requests with u distinct values, sorting the requests takes O(q log(q + 1)) work. With r local solves a route piece visits each vertex and edge at most r times after finding cuts. A schedule piece of size s takes O(r s log(s + 1)) work after job sorting. Each local solve also allows one O(log(q + 1)) jump. Parallel links use O(log(q + 1)) work per offer including ordering the occupied classes. Each piece has r at most u. At most q route or schedule event keys survive aggregation, so sorting these keys and reading all results take O(q log(q + 1)) work.

Signal work includes a linear pair test, all block scans, one bisection per queued child and at most O(n log(n + 1)) work sorting increases for n samples. Scans can revisit each sample at up to u tolerances. Signal output takes O(q log(n + 2)) work. Extra space in all applications is linear in the data size plus q, including pending blocks and output. These bounds count integer operations and assume ordinary dictionary costs.

## Limits and transfer

A single weak bypass can hide a useful route cut. A single very large turnaround can join nearly all jobs into one piece. Long smooth signals may never acquire an early compulsory cut. Extra detection and state checks then cost work. On the coupled job test, jobs starting at zero end at i and pay i, followed by a job starting at m and paying m + 1. For turnarounds 0 through m the best compatible predecessor expires at every step. There are 561 suffix bisections for m = 32 including initialization. As m grows these searches take order m² log m work. The rival's moving cursor takes order m² work. On isolated signal pairs both approaches use the same underlying shortcut.

Other uses include selecting the cheapest supplier per independent product line as a minimum warranty rises. Sum changes in the cheapest qualifying offers. Shared volume discounts, joint capacity limits or a single supplier requirement break independence. An objective that changes with warranty can also invalidate the survival certificate.

## Verification

Run `check.py` with the original module and the rival module as its two arguments under Python 3.10 or later. The checks use both visible seeds, small plan enumeration, split and coupled families, equal scores, repeated and empty queries, signed extremes, impossible routes and totals beyond 64 bits. They compare whole result tuples with exact element types and recheck saved replies after later calls.
