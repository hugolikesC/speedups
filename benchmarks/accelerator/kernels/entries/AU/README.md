# Sparse invalidation with a dictionary of clean answers

`kernel.make(score, post, initial, k, capacity)` processes one frame at a time through `apply(items, changes)`. Passing `None` for the initial fields selects a plain calculation. A dictionary selects watched calculations. With no rank limit each position gets its final value. A positive limit selects positions by decreasing final value, breaking ties by increasing position.

## Tracking conditional reads

A reusable dictionary records each field once per evaluation. Each resident watched key keeps its last trace, including an empty trace when it read nothing. Each field indexes the keys that read it. A batch writes every replacement before scoring and unions the subscriber sets of fields whose values actually changed.

A clean key outside that union is safe. Under determinism its first read is unchanged, so its next read is unchanged too. Induction covers branches, repeated reads and termination. An affected key outside the current demand loses its answer while retaining its trace. Further edits cannot make that missing answer visible. The next request evaluates against the current fields. An identical trace needs no reverse index writes. A different trace replaces subscriptions even if the final value stays equal.

## Avoiding a validation pass

The transferable optimization is to store clean final values directly and represent invalidity by absence. A reordered frame can use `itemgetter` in request order, with no Python loop validating each hit. The dictionary's `__missing__` method repairs up to eight misses during that gather. On more misses or admission pressure, a set of requested keys drives a batched fill. Early repairs remain valid. If necessary, eviction removes unused keys and their edges. Overflow keys use temporary results without tracking. The separate post cache clears when a new entry would exceed capacity. Zero capacity uses direct maps.

A repeated order refreshes only affected members and compares final values. Unchanged replies are reusable. Sparse map changes can patch every matching position in a private list before taking a new tuple.

For small ranked outputs the processor retains a sorted prefix, including some runners-up when selecting multiple winners. Its last score and position define a boundary. Unchanged outsiders still rank below it. Combining the prefix with all changed positions that could reach the boundary and filtering by the exact tie rule therefore finds every current position at or above it. If at least k survive, their sorted prefix is exact. Otherwise the whole row is ranked again.

## Costs and limits

Assuming ordinary hash costs, tracking adds one dictionary write per read. Edits visit the changed fields' subscriber sets, including dormant subscribers. Refresh costs include callback work and comparing or replacing traces. Equality checks, initial position indexing and new full tuples can each cost O(n) for n positions. Ranking p candidates costs O(p log p), with p up to n. One winner can use a linear maximum. Admission pressure can require scanning the whole cache and unlinking evicted edges.

With F fields, capacity C and E recorded dependencies, live entries occupy O(F + C + E) space. E can reach FC, and subscriber sets may retain their peak allocation. Frame scratch including the read recorder takes O(n + C + F) additional slots. Wide edits, changing paths and streams of new keys can make tracking cost more than cheap direct callbacks. The switching thresholds are heuristics.

Run `python3 -B check.py` for direct comparisons, branch switches, capacity checks and retained reply tests.
