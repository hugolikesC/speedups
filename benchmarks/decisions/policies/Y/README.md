# Reusing comparison decisions across points and intervals

Call `query = policy.make(solve)` once for an immutable problem, then call
`query(x)` in stream order. Drop the callable to release its cache. Each
instance owns its data. Use it serially.

## Contract

The input is an integer from 0 through 2**63 − 1. The deterministic solver
may use that setting only in the six rich comparisons with exact built-in
integers, in either order. Bounds can depend on previous comparison results
and can lie outside the input domain. The solver must accept ordinary
integers too. All other computation uses fixed data and the observed
booleans. Replies must be stable and immutable. They can be false, absent
(`None`), unhashable or impossible to compare.

The cache assumes these conditions. It cannot detect hidden dependence on
type or identity, changing configuration, or side effects. Arithmetic,
conversion, storage, hashing or truth testing of the setting itself breaks
the contract. Build a new instance if the underlying problem changes.

## Inference on a miss

A proxy records the inclusive interval of inputs consistent with the
observed comparisons, starting with the entire domain. For example, at 17
the tests `12 < x`, `x <= 40` and `x != 30` all succeed. Every setting from
13 through 29 therefore follows those decisions. Inputs from 31 through 40
also pass the three tests. A later query there must establish its own
interval because the cache keeps only the connected part containing 17.

Each inequality clips one endpoint to preserve the actual boolean, including
a false result. Strict boundaries move by one integer. Equality to a bound
pins both endpoints to that bound. An unequal observation excludes the
bound and keeps the side containing the probe. Python reflects comparisons
with the integer on the left to the corresponding proxy method. A solver
with no comparisons covers the full domain after its first evaluation.

For any input left in the final interval, the first comparison has the
same result. By induction each subsequent comparison has the same operator,
bound and result, since the preceding decisions are identical. This proves
the same complete reply. The clipping rules produce the maximal connected
component for that trace. Overlapping entries would share a trace and
component, so the later probe would have hit the earlier entry. Distinct
resident intervals are therefore disjoint. This justifies testing only
the predecessor among sorted lower endpoints, after looking up singletons.

## Admission and replacement

Single settings go into an integer dictionary. Wider intervals use two
parallel sorted lists, plus a reference to the most recently used range.
Hits mark one bit. No operation compares replies. The next miss after 128
entries triggers replacement. Both classes share the entire capacity.

Each class has a FIFO queue of new entries. Replacement tries the longer
queue first and breaks ties in favor of removing from the incoming class.
This leaves room for young ranges during a flood of unique points and
vice versa. Reused entries reaching the front move into a shared queue of
up to 112 active entries. When that queue fills, a clock sweep clears use
bits until it finds a previously unmarked victim. Every eighth full-cache
miss also checks one active entry, aging or dropping it even when the new
stream produces no hits. These choices are heuristics. They reserve at
least 16 places at capacity for new arrivals while letting old popularity
expire after a change of workload.

Setup creates empty containers. For a capacity K, point lookup takes
expected constant work and range lookup takes O(log K) comparisons after
the recent-range check. A miss pays for the solver, Python dispatch on
each observed comparison, and up to O(K) list shifts and queue operations.
At most 128 completed answers survive between calls, plus O(K) metadata.
The proxy doubles as the entry. A miss can temporarily produce a new
answer before eviction. Answer sizes and solver scratch space are unbounded.

## Checked examples

Run `python3 -B check.py` in this directory. The script compares all
replies with direct evaluation, checks retained replies and separate
instances, and uses weak references to check release. The following
counts are solver evaluations from one deterministic run. Direct calls
evaluate once per query.

| Stream | Distinct inputs | Direct | Cached |
| --- | ---: | ---: | ---: |
| No comparisons | 101 | 101 | 1 |
| Offer packing | 2048 | 2048 | 80 |
| Hot points and bands with cold points | 2624 | 3744 | 1504 |
| Cheap scattered points | 2048 | 2048 | 2048 |
| 129 bands in order | 129 | 516 | 516 |
| Working set change | 2237 | 3332 | 2812 |

In the packing example each demand value selects eligible offers before
a budget optimization. A cache keyed only by identical inputs would have
no hits. Skipping expensive downstream work can also help a planner or
pricing engine whose integer thresholds select a fixed set of options.

A cheap search that pins down every new input pays proxy and bookkeeping
costs with no saved calls. The cyclic scan of 129 bands evicts each band
before its next use. Equality holes can fragment even a constant reply,
and active entries can crowd out a new working set. The counts describe
these streams only. They do not establish elapsed-time improvement.
