# Checking graph updates against full replay

A change can leave the displayed answer fixed while changing the next answer.
For example, start with `x = 1` and `y = 5` and display `2*x + y + 1`. Replacing
both inputs with `x = 3` and `y = 1` still gives 8. Replacing only `y` with 2
must then give 9. An evaluator that discarded the previous edit would give 5.

## Run

Use Python 3.10 or later and the standard library. Run the self-test from this
directory. The second command turns accidental text and bytes comparisons
into errors.

```sh
python3 -B check.py
python3 -B -bb check.py
```

To check a factory already available as `make`, import the standalone module.

```python
from audit import exercise

checked = exercise(make)
print(checked)  # 3207 on success
```

`make(initial, nodes, targets)` receives three tuples and returns an object
with `apply(edits)`. Input positions are numbered from zero, followed in order
by the nodes. Each node is a pair of a pure callable and a tuple of earlier
positions. Each call replaces the specified inputs and returns a tuple with
one value per target in order. The first edit is an empty dict. Values are
exact signed 64-bit Python integers, text, bytes or `None`. Booleans are
excluded.

`audit.reference` has the same interface. It saves only current inputs and the
graph, applies the whole edit, then evaluates every node in order from scratch.
`exercise` compares each result immediately and again after all calls. It checks
types before equality. An `AssertionError` identifies the fixture, zero-based
frame and output slot when applicable. Exceptions from construction and
application retain their original cause.

## Coverage

The audit makes 3,207 calls across 16 fixtures and two additional instances
of the same graph. Those instances receive different edits in turn. The caller
clears and reuses one dict after return, then checks the saved state again
with an empty edit. Other edit dicts are checked for both immediate and
delayed changes.

* Small graphs cover empty inputs and outputs, constants, input targets,
  duplicate targets and parents, reordered arguments, unequal paths to a join,
  changes hidden by a selector and dead nodes between live nodes. Some
  callables are falsy, unhashable and reject equality tests.
* Larger graphs include a 2,049-step chain feeding 129 branches, a 259-argument
  join with 262 target positions, and 18 layers of overlapping modular sums.
  Adjacent edits can cancel at one sum and propagate through both neighbours.
* Every labelled transition is exercised on four binary inputs. Each position
  can be omitted, explicitly set to zero or explicitly set to one. This gives
  `16 × 3⁴ = 1,296` transitions. A second run reverses key insertion order and
  exposes only the main sink. Two inputs ranging over `None`, `0`, `""` and
  `b""` give 400 transitions. The deep graph gets 36 binary transitions.
  Each run also starts with a separate empty edit.

Each transition set forms a directed graph with equal in-degree and out-degree
at every state. A full write can reach any state. An Euler circuit therefore
covers each labelled transition once without resetting the evaluator.
`check.py` counts the distinct edges and actual value changes and checks
explicit traces and formulas. A separate stack-based replay rebuilds text
and bytes values and reuses unchanged output tuples. The self-test also
requires 18 deliberately faulty evaluators to fail with specific diagnostics.

## Limits

Coverage of single transitions does not exhaust longer histories or all graph
shapes. The audit allows precomputation, pruning, full replay and reuse of
correct tuples. It measures no speed or memory use and sets no callback-count
requirements. It cannot detect every transient write, inert retained reference
or unbounded internal history. Keep the audit outside timed runs.
