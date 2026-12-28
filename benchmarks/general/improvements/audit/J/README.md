# Reusing travel reports across changes to unused fares

A ring service offers trips to the preceding stop, the next stop and the stop three places back. Each report lists the minimum cost from every stop to stop zero. The proposed repair checks the three choices at each edited origin. A best step to a lower label or straight to the depot certifies progress. When the only best step costs zero and leads to an equally distant stop, the implementation starts a fresh linear solve.

## A repeated loss on unchanged answers

Consider 128 stops. Stop one reaches the depot for seven. Stops two through 127 can reach their predecessor for free. Every nondepot stop charges eleven to go forward and thirteen for the express trip. The answer is zero at the depot and seven elsewhere.

Over 32 batches, cycle through stops two through nine, alternating the forward fare between twelve and eleven on successive visits. Every write genuinely changes a fare. That edge never helps because its cost alone exceeds seven. The only minimizing choice at each edited stop is the free step to a nondepot predecessor.

The local check therefore rejects all 32 updates. On this input a fresh solve makes one pass over stops three through 127. The final forward exit and both wrapped express exits fail to improve any label. Excluding the initial solve, that gives 32 × 125 = 4000 interior iterations, plus the local checks, initialization and exit tests. The solver copies 4096 label references into additional tuples. The observed history held 33 distinct report tuples with equal values. Identity was used only to count storage after checking correctness.

A control changed the backward cost from zero to one at stops two through 127. The same sequence of forward fare changes still left all answers unchanged within that stream. The ordinary descent check now succeeded and the implementation retained just one report tuple across 33 observations.

For n stops and q such batches the repeated work and retained report slots grow as Θ(nq). The observable output only requires one n-entry report and q + 1 history references when immutable tuples may be shared. The distinction matters when snapshots are retained, even if a single full solve is affordable.

## A sufficient check for changed edges

The audit includes a small alternative guard. Coalesce aliases to each origin's final row and keep the old distance vector d. For a changed cost from i to j, compute the threshold d[i] − d[j]. Reject if the new cost falls below it or if the old cost equaled it. Ignore outgoing edges of the destination. Commit the new rows even when reusing the report.

The first condition preserves every inequality d[i] ≤ cost + d[j]. Adding these inequalities along any path shows that no new route beats its old label. Every old shortest path used only edges at equality. The second condition preserves all of them, so each old minimum is still achievable. This argument works with zero-cost cycles and needs no per-stop parent array.

The guard performed one threshold test per batch on the 128-stop example and kept one report tuple. It also paid to normalize each index, save the last row and compare three fare fields. A practical integration could apply the check only when the ordinary descent test is inconclusive, provided the original labels and overwritten rows are still available. The audit tries the guard first and uses the independent reference on rejection. The guard can reject a harmless change to one of several optimal edges. Recording a particular shortest-path tree, as in the original tree control, can accept more changes at the expense of maintaining the tree.

An analogous check can protect a dependency schedule with zero-duration milestones. For a longest-path schedule, reverse the inequality and preserve the edges of an existing critical path. The costs and dependency graph must contain all inputs that determine the reported times.

## Why equality alone fails

In a separate seven-stop case, stops one and two reach each other at zero cost. Stop one has an exit to the depot costing two and every other alternative costs twenty. Raising that exit to nine leaves the old minimum equations satisfied through the free cycle. Neither stop can actually reach the depot for two anymore. The candidate and the guard with recomputation both returned nine for both stops.

## Independent checks

Pass the original module followed by the proposed module to `audit.py` using Python 3.10 or later. The reference for travel uses Bellman–Ford over at most n − 1 hops. A simple optimum exists because costs are nonnegative. The sum of all one-stop backward fares plus one bounds the cost of every optimal trip from above.

The audit exhausts 4681 binary cost configurations on rings of sizes one through five with fixed depot costs. It solves each from scratch and also visits each size in reflected Gray code order, flipping one edge per update. Additional rings exercise both wrapped express edges on one shortest path, large integer fares, repeated assignments, negative aliases and empty commits.

A 64-stop pair tests changes to three, four and five labels around the local write budget of four. The second instance adds a potential difference p[i] − p[j] to each edge from i to j. The potentials alternate between zero and −4. All costs remain nonnegative, and some backward fares become zero. Along every path the differences telescope to p[i] because p[0] is zero. The audit checks that every distance shifts by precisely this amount after every commit.

Smaller checks build upper profiles by taking the farthest maximum slope, line breaks by literally joining words with spaces and priority positions by counting smaller priority and index pairs. They include all four-row configurations from small alphabets, coincident insertions, separated drops and long reflows. The audit compares complete nested tuple and integer types in commit order and rechecks saved histories after unrelated calls.

The independent reference, direct solver and proposed repair agreed on 9908 reports in 4704 jobs. The alternative guard with reference fallback also matched on the 9463 travel reports. The audit rechecked 21 pairs of earlier histories. These finite checks do not establish general correctness, elapsed speed or the frequency of free transfers in a real network.
