# Propagate changes in topological order

Keep one engine for a fixed directed acyclic graph. Inputs come first,
followed by `(function, parents)` pairs in topological order. Each edit
replaces input values. Each answer is the complete tuple in target order,
including repeated targets and direct input targets.

```python
from candidate import make

nodes = ((max, (1, 0)), (lambda a: a + 4, (2,)))
graph = make((8, 3), nodes, (3, 2, 0, 3))
assert graph.apply({}) == (12, 8, 8, 12)
assert graph.apply({0: 2}) == (7, 3, 2, 7)
assert graph.apply({}) == (7, 3, 2, 7)
```

Use Python 3.10+ and the standard library. Callbacks must be total, pure
and deterministic. Equal values of the same type must be interchangeable.
Allowed values are plain signed 64-bit integers, strings, bytes and `None`.
Booleans are excluded. The caller supplies a valid graph and serial edits.

## What runs after an edit

Construction walks backwards from the targets to build reverse edges,
then evaluates each reachable computation once. It compacts the indices
if more than half would be unused. Repeated argument positions keep their
order but share a single scheduling edge.

All changed inputs are installed together. Their users enter a min-heap
of node indices. A pending bit merges notifications from multiple paths.
A sole successor that precedes the heap minimum can run immediately.
Every parent precedes its users, so a node runs only when its arguments
are final. If its output keeps both its type and value, propagation stops
along that path. A final virtual node refreshes the target tuple.

For broad edits the engine can finish with a single forward scan. A bit
means queued before a node's turn and changed afterwards. The scan calls a
function only for an explicit notification or a changed parent. Earlier
heap work has cleared its own bits and marked all affected successors,
so the scan cannot repeat those calls.

With `S` retained index slots the switch threshold is the larger of eight
and `ceil(S/16)`. It takes that many changed inputs, distinct pending
events, or completed branching nodes plus pending events to switch.
The threshold limits scan overhead on sparse edits. It does not bound
the cost of inspecting large argument lists.

## Costs and checks

Setup scans the relevant index range and reachable edges. Persistent
storage is linear in the target ancestors, their edges and the target
list, plus current values. Sparse work visits changed inputs and affected
users, with at most logarithmic heap cost per queued node. Broad changes
and cheap callbacks can make a full recomputation faster.

Run `python3 -B -bb check.py`. It checks full results and callback traces
against independent eager passes. In its six-frame example, a pair of
edits preserves a sum and saves both downstream calls. The engine makes
seven calls across all frames. Evaluating the three reachable functions
on every frame would make eighteen. These counts include initialization.
