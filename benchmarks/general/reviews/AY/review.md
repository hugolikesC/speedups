# Review of first-failure predicate ordering

**Verdict — a useful niche optimization.** The backwards sweep correctly
limits each row to one extra callback. Its optimality is for a worst-case
bound on *replaying the pilot* given only first failures. Those answers
already exist. Choosing a plan cannot recover their cost. Neither future
work nor the cost of one extra call is controlled by that optimum.

## A competing baseline

Consider shipment reservations. Each product needs four units per bin
on average across its assigned bins. Each check sums a fixed number of
stock quantities. A shipment passes only if all products qualify. The
input schema supplies the bin counts before any rows arrive. All methods
use the same checks, order of rows and complete Boolean results.
Other candidates include audio level checks that sum squared samples over
fixed windows and geometry filters that evaluate sparse linear inequalities.
Their work units would be samples and nonzero coefficients, respectively.
Only the shipment application is measured here.

Try the **previous rejecting slot** first, then the original order skipping
that slot. Keep the hint on a pass. This uses one index, no training and
no rearranged list. Every row starts from the original order with at most
one slot pulled forward, so it satisfies the same extra-call limit.
Repeated moves on an already reordered list would lose that property.

Each row below covers 512 shipments. The first two streams have identical
masks, equal check costs and identical first-failure counts in **every**
32-row period. Every eighth shipment passes. Of the other 28, fourteen
fail product 15 and fourteen fail product 16, either in runs or alternating.

| Stream | Unit | Fixed | Previous | Sweep | Weighted | Weighted, cap 8 |
|---|---|---:|---:|---:|---:|---:|
| Runs | calls | 7,968 | 1,951 | 5,028 | 5,028 | 5,028 |
| Alternating | calls | 7,968 | 8,191 | 5,028 | 5,028 | 5,028 |
| Reservations | calls | 4,912 | 2,559 | 1,552 | 1,762 | 4,912 |
| Reservations | bins read | 46,912 | 52,864 | 50,377 | 40,612 | 46,912 |
| Density | bins read | 21,696 | 10,000 | 12,666 | 12,021 | 20,256 |
| Reversal | bins read | 2,240 | 2,071 | 25,280 | 25,280 | 2,240 |
| Broad | calls | 8,448 | 8,463 | 8,448 | 8,448 | 8,448 |

Temporal locality alone changes the better choice. The reservations
case also overturns the call-count ranking **without drift**. The first
product uses one bin, the middle ten use two apiece and the last uses
96. Each period has seven first-product failures, 21 last-product
failures and four passes. The sweep moves the last check to first. The
weighted plan leaves the cheap rejector ahead of it. In reversal, all
32 pilot rows fail only the last check and all 480 remaining rows fail
only the first. One extra 48-bin check costs 23,040 additional reads.

## Improvement for fixed costs

Give each slot i a known positive additive cost c[i]. Let h[i] count
pilot first failures. A row stopped at i must stop by the new position
of i, so charge the cumulative cost through i. Charging all checks on
passes completes a tight worst-case bound, since every unobserved
suffix could pass. Hidden correlations need no independence assumption.
The checks themselves must be pure, total and executable in any order.

All permutations delaying each slot by at most one are disjoint rotations
of consecutive intervals. If the first remaining position l takes slot r,
then l must go next, followed by l+1 through r−1, each at its deadline.
Repeat on the suffix. The saving from bringing r to l is exactly

    h[r] * sum(c[l:r]) - c[r] * sum(h[l:r])

in this bound. Compared with staying in place, take the best interval
ending at r plus the optimum strictly before l. For a per-row extra work
cap B, decline rotations with c[r] > B. A delayed original first failure
sees at most that one new slot. A row failing only at the first displaced
slot proves the restriction necessary for arbitrary outcomes.

Only positive-hit endpoints need consideration. A zero-hit endpoint
cannot improve the score, and extending a profitable interval left over
zero-hit slots costs nothing in lost earlier gain. Thus candidate starts
are zero and positions just after positive hits. Prefix sums and a
dynamic program use O(m + u²) work and O(m + u) space for m slots and
u distinct first failures, at most 32 here. Two products per candidate
suffice. The implementation may decline the optimum below 32 units of
pilot credit. The threshold is heuristic.

A local swap by hits per cost is insufficient. In the density case
costs are (1, 32, 1, 16) and hits (4, 0, 3, 21). Such a sweep moves
slot 3 before slot 2 for 96 units of credit. Moving slot 4 into second
place instead earns 21 × 33 − 3 × 16 = 645.

## Accounting and replay

All counts include pilot callbacks. Input construction, diagnostic
counters and mask verification are common harness work. Each method
gets m predicates and writes 512 results. No plans persist between
batches. Previous tries the hint 511 times in both equal-cost streams.
It indexes 1,520 fallback positions and changes hints 32 times on runs,
versus 7,968 positions and 448 changes on alternating input.

Each sampled block initializes m counters, records 32 outcomes and uses
two bounded iterators. In reservations both planners index 307 pilot
calls and copy 12 check references. The sweep compares 11 pairs and
writes 22 reordered references. Weighted reads 12 widths once, forms
13 cumulative costs, scans 12 slots, adds two states to a base state,
evaluates three candidates, backtracks twice and writes 11 references.
Its 6,300 avoided bin reads and 3,150 avoided calls versus fixed must
pay for this work. In broad, 32 distinct failures force 528 candidates
with no gain. Prefer the linear sweep for equal costs and direct order
for cheap or unstable predicates. Variable or unknown costs invalidate
the weighted guarantee. No elapsed-time inference is warranted.

Run `python3 -B independent.py` with Python 3.10+. It compares full masks
and retained answers, checks per-row bounds, exercises block edges and
co-failures, and exhaustively compares 3,108 small weighted problems
against feasible permutations. The standalone sweep was also checked
against the reviewed implementation on all 16 input sets, including
per-row calls and bin reads. The method combines predicate ordering
with weighted completion costs and interval dynamic programming.
