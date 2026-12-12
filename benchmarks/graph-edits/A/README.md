# Incremental evaluation with a bounded forward sweep

Use this evaluator when a fixed computation graph receives repeated edits to
its inputs. It returns the complete ordered tuple of target values on every
call. Python 3.10 or later and the standard library are sufficient.

```python
from candidate import make

initial = (8, 3)
nodes = ((max, (1, 0)), (lambda a: a + 4, (2,)))
graph = make(initial, nodes, (3, 2, 0, 3))
assert graph.apply({}) == (12, 8, 8, 12)
assert graph.apply({0: 2}) == (7, 3, 2, 7)
assert graph.apply({}) == (7, 3, 2, 7)
```

## Contract

Inputs occupy the first indices. Each subsequent node supplies a callable and
an ordered tuple of earlier indices. Repeated arguments, zero arguments,
duplicate targets, input targets and empty target tuples are valid. Supply
tuples for the graph and a dictionary of input replacements for each frame.
Start with an empty dictionary. Calls on an instance are sequential.

Values are exact built-in signed 64-bit integers, strings, bytes or `None`.
Booleans are excluded. Callbacks must be total, pure, deterministic and
insensitive to object identity for equal values. The evaluator trusts this
contract. It never hashes or compares the callbacks.

## How the sweep works

Construction scans backward from the targets, keeping only operations that
can contribute to a result. Prepending each such operation to a shared chain
gives a topological traversal. Each input with reachable consumers holds a
reference to the first one. A late edit can therefore skip the entire prefix in
constant time. Construction evaluates every reachable node once, including
constants, and prepares the initial output.

An update installs all replacements before invoking callbacks. It marks actual
changes with a fresh token and starts at the earliest consumer of any changed
input. Initially the sweep extends through the last immediate consumer of
those inputs. Each changed result can extend that limit to its own last
consumer. Small calls use direct indexing for one, two or three arguments.
Wider calls use `itemgetter` to preserve argument order and multiplicity.

When a node is reached, every parent already has its final value. A callback
runs once if any parent changed. Otherwise its saved result is still valid by
purity. Only a change in type or value propagates. This rule tests types before
equality so mixed bytes and strings work under `-bb`. No affected consumer can
fall beyond the stopping point because its changed parent would have extended
the limit to include it. A changed input that is itself a target triggers a
fresh projection even if it has no consumers. Earlier tuples remain usable.

## Cost and limits

For `V` total inputs and nodes, `E` parent positions of reachable nodes and
`T` targets, setup takes O(V + E + T) work plus the initial callbacks.
Storage is O(V + E + T) references plus the values themselves. Input entry
points share suffixes. At most one change token per vertex remains referenced.
The evaluator keeps no edit dictionaries or history of results.

A frame pays for the edits, the live operations in the swept interval, parent
positions examined or gathered, comparisons and callbacks. A changed reachable
input also costs O(T) to project the output. Empty updates return the saved
tuple immediately. Widely separated changes can span unrelated branches, and
an unchanged wide join may require checking every argument. Dense edits or
very cheap callbacks can make direct evaluation faster.

## Checks

Run `python3 -B -bb check.py`. The suite compares each output against a fresh
full evaluation. A separate trace checks the exact calls and arguments expected
from this sweep. It exercises cancellation, unhashable callbacks, a chain of
1,800 nodes, a 256-argument join, 729 ordered state transitions, all 1,911
three-node wiring patterns with two inputs and arities up to two, and 80
seeded random graphs.

In the six-frame cancellation test the sweep invokes callbacks 22 times. Seven
run at setup, five on each of three changing frames and none on two no-op
frames. Recomputing the seven reachable nodes every frame would make 42 calls.
These counts measure work saved. Elapsed time also depends on the cost of
each callback and the sweep itself.
