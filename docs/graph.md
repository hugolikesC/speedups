# Update a calculation graph

Use `Graph` when you know which inputs changed and need the same set of
answers repeatedly. Declare the inputs and their dependencies once. Send
all replacements for a step together. The evaluator can reuse unaffected
values and stop a chain when an intermediate value stays equal.

## An order total

Amounts are in cents. The subtotal is an answer itself and also contributes
to the total.

```python
from operator import add, mul
from speedups.graph import Graph, EditGraph

g = Graph()
price = g.input(240)
quantity = g.input(3)
subtotal = g.call(mul, price, quantity)
shipping = g.input(50)
due = g.call(add, subtotal, shipping)

order = g.compile(due, subtotal)
original = order.apply({})
assert original == (770, 720)
assert order.apply({quantity: 4, shipping: 0}) == (960, 960)
assert order.apply({price: 250}) == (1000, 1000)
assert original == (770, 720)
```

Each `input(value)` creates a distinct handle. Reuse a handle to share a
source. A `call(fn, *refs)` declares a calculation over earlier handles
from this graph. It records the callable without invoking it. Calls can
have repeated arguments, no arguments or an unhashable callable.

`compile(*targets)` creates an independent runner and computes the initial
values needed for those targets. `apply({})` returns the current complete
tuple. Targets can repeat, refer directly to inputs or be empty. The
answer preserves target order. You can keep old answers. Adding declarations
to the builder has no effect on existing runners.

## Inputs and operations

Use plain signed 64-bit integers, strings, bytes or `None`. Booleans,
subclasses and mutable objects are outside the contract. `None` replaces
a value like any other input. Use a plain dictionary for each edit batch.
The compiled runner checks every edited handle and replacement before
applying the batch. Only inputs that existed at compilation are editable.
Invalid handles, operations used as inputs and out-of-range values are
rejected without changing the runner.

Callbacks must be deterministic, side-effect free and defined on all
values encountered. Return values in the same immutable domain. Values
with the same type and equal contents must be interchangeable. The
evaluator trusts these callback guarantees. Pass changing data as explicit
inputs. A callback that consults a clock, reads a changing global or
depends on object identity can produce stale answers. Computations outside
the selected targets' dependencies can be skipped entirely.

Use one caller at a time. An unexpected exception during evaluation
propagates and disables that runner because some cached slots may already
have changed. Subsequent valid updates raise `RuntimeError`. Start a new
runner and supply the desired current input state. Compilation starts
from the declared initial values. Re-entry during evaluation is rejected.

## Integer slots for existing graphs

`plan(*targets)` returns three tuples. Inputs occupy the first slots in
declaration order. Each operation occupies the next slot in call order.
Its pair contains a callable and the ordered tuple of earlier slots.
The last tuple lists the requested outputs. Continue with the order
graph from the first example.

```python
initial, nodes, targets = g.plan(due, subtotal)
assert initial == (240, 3, 50)
assert nodes == ((mul, (0, 1)), (add, (3, 2)))
assert targets == (4, 3)

raw = EditGraph(initial, nodes, targets)
assert raw.apply({}) == (770, 720)
assert raw.apply({1: 4, 2: 0}) == (960, 960)
```

`EditGraph` accepts a trusted plan directly. Use nonnegative plain
integer indices and keep the plan fixed. Construction assumes valid
topology, targets, callables and initial values. On updates, this interface
checks all dictionary keys before any replacement. Keys must be plain
integer input slots. It trusts the replacement values. A plan with an
invalid dependency or a value outside the supported domain can yield
wrong results. Take all three tuples from the same plan, since adding an
input can move the operation indices in a later plan.

## Cost and limits

Creating the handle plan takes a pass over the declarations, dependencies
and targets. Compilation also builds the execution schedule and computes
reachable initial values. Translating the edit dictionary costs a pass
over its entries. The caller discovers changes upstream. Factor all these
costs into a comparison with recomputing directly.

The evaluator adapts between processing changed values individually,
selecting affected instructions and sweeping the reachable graph. Broad
edits, shifting patterns, long result tuples and cheap callbacks can make
recomputation faster. A full sweep may repeat expensive calls even when
their arguments stayed equal.

For `m` inputs and `n` declared operations, an optional index can use up
to one logical byte per input and operation pair. Direct event masks,
Python objects and temporary storage add memory. If `n * (m + n)`
exceeds 2²⁴, the evaluator uses linear scheduling storage and full passes
for relevant changes. The switch can cause a sharp change in time and
memory even for one additional input. The cutoff gives no fixed bound on
process memory, stored values, graph edges or answers held by the caller.

See [the comparison across calculation graphs](../benchmarks/graph-edits/RESULTS.md),
[the memory boundary tests](../benchmarks/graph-edits/verification/README.md)
and [the full application results](../benchmarks/pipeline/RESULTS.md). The
research evaluator lacks the package safeguards. Direct implementations
can remain faster, especially on the initial response and when changes
reach nearly every output.
