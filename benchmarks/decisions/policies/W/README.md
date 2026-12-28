# Inferring missed reuse from cached single settings

Use `fn = policy.make(solve)` for one fixed dataset and call `fn(x)` in
request order. The procedure must be pure and deterministic. Its only
use of the setting is to compare it to plain integers in either operand
order. The setting ranges from 0 through 2⁶³−1. Replies must be immutable
and independent of the setting except through comparison outcomes.

A loading planner illustrates the opportunity. The departure cutoff
selects packages by their release times. A knapsack calculation then
chooses the highest value load. Two different cutoffs between consecutive
releases admit exactly the same packages. A hit can skip both the
selection and the packing calculation.

## Why a cached answer is valid

On a traced miss the procedure runs once with a comparison proxy. The
proxy keeps inclusive bounds. For example, a true `x < b` lowers the
upper bound to at most `b - 1`. A false outcome raises the lower bound
to at least `b`. Python dispatches reflected comparisons to the opposite
operator on the proxy. Equality with b restricts the setting to b.
Inequality excludes b, so the proxy keeps the side containing the
observed setting. With no comparisons the entire domain survives.

For any setting still inside the bounds, the first result is unchanged.
Inductively the next comparison and its integer operand are unchanged,
and its result is also preserved. This proves the entire trace and reply.
The retained interval is the maximal connected component of the trace
containing the query. Excluded points can split a trace into several
components. Distinct components are disjoint because any shared point
would have a unique deterministic trace and a unique component in it.

## Measuring opportunities during fallback

A direct miss runs the procedure once with the integer and stores a
singleton. A later traced miss producing a wider interval can subsume
several such entries. Two binary searches locate their slice in the
sorted starts. Every entry in that slice must be a direct singleton.
An earlier inferred component intersecting the new one would already
have covered the current miss.

If the slice has k entries, at least k + 1 distinct misses in that
component are known, including the new probe. Tracing the earliest and
keeping its certificate through this probe could have served at least
k of them as hits. The evaluator replaces the slice with one interval.
This counts witnessed opportunities only. It ignores evicted witnesses
and unsampled components. It assumes retention for the local comparison
and gives no bound on net savings under a different eviction history.

The evaluator starts with 12 traced misses. Without evidence it takes
3 direct misses, probes once, takes 7 direct misses, then probes at
alternating strides of 16 and 15 misses. Each subsumed singleton supports
eight further trials, up to 24, keeping any larger remaining allowance.
An interval without such evidence can renew at least eight trials on
its first hit at a different setting. Exact repeats never renew trials.
These are heuristic choices favoring expensive procedures. A single
popular interval cannot fund tracing indefinitely.

A last interval check precedes binary search. An ordered dictionary
tracks recency. At most 128 entries survive a call, with one sorted
start per entry. Hits take constant or logarithmic lookup work. Inserts,
coalescing and eviction can move a linear number of starts. Tracing adds
Python work per comparison. Direct calls still pay cache maintenance.
Discarding the evaluator releases its cache. Reply sizes are unbounded.

## Checks and limits

Run `python3 -B check.py`. The harness counts policy calls to the solver
separately from one direct reference call per query. It checks types and
saved replies after release. The table shows selected deterministic
examples. Counts exclude wrapper, comparison and storage costs and give
no runtime estimate.

| Stream | Direct calls | Distinct settings | Policy calls to solver |
| --- | --- | --- | --- |
| Load planning | 518 | 514 | 9 |
| Nested tariff | 646 | 642 | 13 |
| Cheap scattered settings | 384 | 384 | 384 |
| Exact repeats | 288 | 96 | 96 |
| Cycling through 129 singletons | 387 | 129 | 387 |
| Fine then coarse | 268 | 268 | 23 |
| Early evidence | 30 | 30 | 23 |
| Regular bursts | 184 | 184 | 140 |
| Bursts aligned with direct gaps | 179 | 179 | 179 |

In the early evidence stream, after 12 singleton misses the direct
settings 542, 513 and 512 are all covered by the probe at 541. The
three witnesses renew tracing before seven new intervals arrive.
The original interval is never queried again. Each new interval then
serves one different setting. In the aligned bursts every wide region
falls between probes. All solves are paid even with substantial
potential reuse. Cheap scattered requests and a working set just above
capacity can also pay overhead without saving any evaluations.
