# Reusing a comparison result across nearby integer settings

The layout rule in `check.py` chooses two columns at widths 700 and 780. Its comparisons at 700 establish the inclusive interval 640 through 767. At 780 they establish 769 through 799. Merging these intervals would give a wrong answer at the special width of 768. A separate comparison changes the layout again at 800.

## Contract and proof

`make(solve)` returns a callable for one sequential stream and one immutable dataset. The solver must be pure and deterministic. Its sole use of the setting is through the six rich comparisons with plain Python integers, on either side. It cannot inspect, retain or return the setting. Ordinary direct calls must work too. Replies are immutable and may be unhashable or false.

A probe starts with the domain from zero through 2⁶³−1. Each comparison returns the actual Boolean result and intersects the bounds with the matching integer half-line. Equality pins both endpoints. For unequal operands the probe keeps the side containing the sample. Reflected comparisons reverse the operator.

Every setting in the final interval therefore makes the same first decision. Inductively it reaches each later comparison with the same bound, even when earlier decisions determine that bound. The final answer is identical. Two probed intervals that intersect must coincide because their shared point follows the same path and the same side of every excluded integer. Exact answers from direct calls can safely sit inside a learned interval.

## Online policy

The last answer needs only two endpoint checks. A dictionary holds up to 127 records by lower endpoint. A sorted list of wider interval starts supports predecessor search. Eviction removes the oldest key. One more slot covers a direct answer outside the index. Nothing compares or hashes a reply.

After three consecutive probe misses, the evaluator skips tracing for one call. Further misses increase the pauses to 3, 7, 15, 31 and at most 63 calls. A hit cancels the pause. While only singletons have appeared and space remains, direct answers can fill the dictionary. After that, paused misses bypass the index and retain just the last direct answer. This can skip an older valid answer or delay finding a newly useful range.

## Checks

Run `python3 -B check.py`. Counts include every invocation of the wrapped solver, with either an integer or a probe. The separate reference evaluates every request.

| Input | Requests | Distinct settings | Solver evaluations |
| --- | ---: | ---: | ---: |
| Window resizing | 4,096 | 4,096 | 10 |
| Two cheap decisions | 1,024 | 4 | 2 |
| Shuffled singleton lookups | 2,048 | 2,048 | 2,048 |
| Recurring singletons | 1,150 | 23 | 23 |
| Change in locality | 2,176 | 2,048 | 2,081 |
| Repeated eviction | 1,792 | 672 | 769 |

The shuffled case saves no evaluations. A probe adds Python work per comparison. Lookup, insertion and result retention can also outweigh any saved work, particularly for simple comparisons. These counts measure calls only.
