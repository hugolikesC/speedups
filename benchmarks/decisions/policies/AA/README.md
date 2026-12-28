# Reusing comparison decisions as a workload changes

Wrap a deterministic procedure with `fn = policy.make(solve)` and call `fn(x)` in stream order. Construction creates empty containers and makes no calls to `solve`. Each miss runs the procedure once. A hit returns the stored answer without running it.

Consider a service that checks hundreds of price windows at a requested time and sorts the eligible quotes. A request for time 37 might establish that the same windows apply for every integer from 24 through 63 except 30 and 52. One evaluation then covers 24 through 29, 31 through 51 and 53 through 63. The next request can have a new timestamp and still get the complete sorted result. The same method fits threshold based routing, capacity planning and tier selection.

## Contract and proof

Use a fresh engine per immutable dataset. The setting is an integer from 0 through `2**63 - 1`. Its only use in the procedure is comparison with exact built-in integers in either operand order. The six comparisons return ordinary booleans. Bounds can depend on earlier outcomes. The procedure must also work directly on integers. It cannot inspect, retain, convert or otherwise use the setting, or depend on side effects. Replies must be stable and immutable. The engine never hashes, compares or truth tests them.

A probe runs the original procedure with a comparison proxy. It starts with the whole domain and tracks a lower bound and an exclusive upper bound. Each comparison returns the actual outcome and intersects the current set with the corresponding constraint.

* For `x < b`, a true result cuts the upper end to at most `b`, and a false result raises the lower end to at least `b`.
* For `x > b`, a true result raises the lower end to at least `b + 1`, and a false result cuts the upper end to at most `b + 1`.
* The inclusive operators use the complementary outcomes. Python dispatches reflected comparisons to the proxy with the correct orientation.
* Equality fixes one point. Inequality excludes one point. Up to four distinct exclusions are recorded inside the bounds. On overflow the proxy keeps only the side of the new exclusion containing the actual query. This can discard useful settings. The remaining exclusions split the final interval into at most five nonempty pieces.

Every retained setting satisfies each observation. By induction, matching earlier outcomes gives the same next comparison and bound. Hence the full reply is valid throughout each piece. Different traces disagree at a first comparison, so their sets are disjoint. Within one trace every cut lies at an order boundary or an excluded point. Even overflow discards whole connected components. Two stored pieces therefore coincide or are disjoint. This justifies predecessor lookup and skipping duplicate starts after partial eviction. With no observations the first probe covers the whole domain.

## When to probe

Start with 16 probes. Each cache hit restores this budget. After 16 consecutive misses, bypass inference for 1, 3, 7, then 15 missed calls between probes. Longer droughts alternate gaps of 31 and 30 to vary the sampled position in periodic streams. Bypassed calls use ordinary integers. Cache lookup stays active.

Keep the skipped arguments for one gap. A repeat without a cached reply triggers an immediate probe. If a probe covers any skipped argument, even a different one, restore the full budget. This tests whether a recent call could have benefited from reuse. It requires no comparison of replies. The schedule is a heuristic.

## Space and overhead

The cache holds at most 128 entries in total. Each traced piece takes one slot, even if several share a reply. A direct answer can occupy an unused slot under its exact argument. Such answers can overlap later pieces and are discarded first. Once those slots are gone, insertion evicts the least recently used traced piece. The last traced hit or insertion is also available by a single interval check.

Exact starts use a dictionary. Wider pieces have a sorted list of starts for binary search. Insertions and removals can shift up to 128 list elements per piece. A probe adds proxy dispatch and bound maintenance per comparison, sorting up to four exclusions and checking up to 31 skipped arguments. Direct calls still pay for lookup and bookkeeping. The engine keeps no history beyond these bounded structures. Reply sizes are unrestricted. Dropping the callable releases its cache.

## Checked examples

Run `check.py` with Python 3.10 or later. The table counts procedure evaluations on fresh streams. Direct evaluation runs once per request. Separate reference checks compare full answers and are excluded from both columns.

| Stream | Distinct settings | Direct | Policy |
| --- | ---: | ---: | ---: |
| Quotes | 4096 | 4096 | 64 |
| Quote changes | 4352 | 4352 | 362 |
| Phase changes | 6144 | 6144 | 2144 |
| Distinct singletons | 1024 | 1024 | 1024 |
| Singleton repeats | 96 | 1152 | 96 |
| Eviction cycle | 258 | 1548 | 774 |
| Periodic groups | 430 | 430 | 120 |
| Probe alignment | 424 | 424 | 424 |

Each quote evaluation checks 512 offers and sorts eligible pairs for the cheapest five. The changing stream interleaves two bursts of one-setting offers with shuffled requests across 64 wider regions. It required 185344 offer visits against 2228224 direct visits. Exact argument memoization alone would miss every request in that stream.

The other examples use binary search. With 1024 unique singleton outcomes the schedule implies 51 probes and 973 direct calls. All 1024 evaluations remain necessary for this policy. The eviction cycle revisits 129 regions in order. In the aligned stream every probe lands on a new singleton while all 392 skipped settings belong to one reusable region. This defeats the heuristic completely. Cheap procedures can also cost more with the wrapper, and isolated hits can cause excess probing. These counts establish no elapsed time improvement.

The checks include both operand orders, extreme bounds, random nested decisions, repeated exclusions, partial eviction, opaque unhashable replies, interleaved engines and saved answers. A weak reference check exercises the entry limit and prompt release on regular CPython.
