# Updating a fixed computation graph

Use Python 3.10 or later with the standard library. Each call to `make`
creates an independent evaluator and computes its initial values.

```python
from candidate import make

graph = make((8, 3), ((max, (1, 0)), (lambda x: x + 4, (2,))), (3, 2, 0, 3))
assert graph.apply({}) == (12, 8, 8, 12)
assert graph.apply({0: 2}) == (7, 3, 2, 7)
assert graph.apply({}) == (7, 3, 2, 7)
```

Inputs come first, followed by nodes in topological order. Each node gives
a pure, deterministic, total callback and a tuple of earlier indices.
The targets are indices in the same numbering. Inputs and callback results
must be plain signed 64-bit integers, strings, bytes or `None`. Booleans
are excluded. Equal values must be interchangeable. Calls are sequential.

## Scheduling

A backwards pass drops computations that cannot affect a target. It assigns
the earliest remaining operation the highest bit in a set of pending events.
One extra bit records whether a target changed. Multiple parents can set the
same event. The callback still receives every argument in its original order,
including duplicates.

All input replacements take effect before any callback runs. Taking the
highest pending bit always visits a node after any changing parents. If its
result has the same type and value as before, this path stops. Otherwise its
children become pending. Each operation runs at most once per update.

The evaluator tracks the amount of work for groups of similarly sized edits.
It can switch from individual events to two other schedules.

* When no path stopped early, the visited instructions include every
  descendant of the initial events. The same initial bit set can safely
  reuse that list with new values. For varying sets, a backwards pass can
  instead build a descendant mask for each input. Combining masks selects
  the required instructions in topological order. The last repeated
  selection can reuse a materialized list.
* Broad edits can use a full pass. A switch during propagation starts at the
  earliest pending node, since all earlier values are already current. If a
  later sweep leaves all targets unchanged, the evaluator tries individual
  events again.

Only the choice of schedule is heuristic. Every path produces the complete
ordered tuple, and callers can keep earlier results.

## Costs and limits

A sparse update visits only activated nodes, but operations on wide integer
masks cost more than operations on small integers. A selected pass can scan
one byte per instruction. A full pass can repeat expensive callbacks whose
arguments stayed equal. Changing edit patterns can make a learned choice
slower than direct recomputation.

Direct event masks can take one bit per source and instruction pair.
The optional descendant index uses one logical byte per input and instruction
pair, plus integer overhead and temporary masks during setup. When the node
count times the total number of inputs and nodes exceeds 2²⁴, the evaluator
uses storage linear in the graph size and runs full passes for relevant
changes. It keeps no growing history of frames.

```sh
python3 -B -bb check.py
```

The checks compare each frame with an independent full recomputation. They
exercise joins, repeated parents and targets, type changes, hidden branches,
constant and unused nodes, unhashable callbacks, long chains, changing edit
sizes and caller reuse of the edit dictionary.
