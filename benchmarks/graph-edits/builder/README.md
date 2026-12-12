# Build a calculation graph with Python references

`Graph` translates a few explicit declarations into the integer slots
used by an evaluator. You choose the engine. The builder does no code
generation and does not intercept ordinary Python expressions.

## Example

This example uses the small full evaluator in `check.py`. Substitute
any factory that accepts the same plan to try a different evaluator.
Amounts below are in cents.

```python
from operator import add, mul

from builder import Graph
from check import Full

g = Graph()
price = g.input(240)
quantity = g.input(3)
subtotal = g.call(mul, price, quantity)
shipping = g.input(50)
due = g.call(add, subtotal, shipping)

order = g.compile(Full, due, subtotal, due)
assert order.apply({}) == (770, 720, 770)
assert order.apply({quantity: 4, shipping: 0}) == (960, 960, 960)
assert order.apply({price: 250}) == (1000, 1000, 1000)
```

Each call to `input` creates a distinct source, even if two sources start
with equal values. Reuse its handle wherever the same source is needed.
`call(fn, *references)` records an operation on earlier handles from the
same graph. It does not invoke the function. Repeated arguments, zero
arguments and unhashable callables work. Inputs may follow operations.

## Plans and runners

`g.plan(*targets)` returns three tuples. Inputs come first in declaration
order. Each subsequent slot corresponds to one `(fn, parent_indices)`
pair in call order. The targets are integer indices in the requested
order, including repetitions. For the example above,

```python
initial, nodes, targets = g.plan(due, subtotal, due)
assert initial == (240, 3, 50)
assert nodes == ((mul, (0, 1)), (add, (3, 2)))
assert targets == (4, 3, 4)
```

`compile` calls `factory(initial, nodes, targets)` once. Its result must
have an `apply` method accepting an integer-keyed dictionary and returning
an ordinary tuple with one value per target. Use a fresh engine per
compilation. Start with an empty edit dictionary for the initial answer.
Subsequent edits replace inputs and leave unmentioned inputs unchanged.

The runner validates every edit before sending a fresh dictionary to
the engine. Only input handles that existed at compilation are accepted.
Appending new declarations can change the numbering in a new plan. Existing
plans and runners stay bound to their own snapshot. A rejected edit batch
never reaches the engine. Exceptions inside a factory or engine propagate,
with recovery determined by that engine.

## Contract and costs

External input values and replacements must be plain signed 64-bit Python
integers, strings, bytes or `None`. Booleans and subclasses are rejected.
`None` is an ordinary replacement value. Operations must be deterministic,
side-effect free and total for the supplied inputs, and must return values
in the same domain. Equal values of the same type must be interchangeable.
The builder preserves callback identity. It trusts these callback guarantees
and checks the engine's result tuple type and length.

Plan construction visits declarations, argument references and targets
once. A runner stores one mapping entry per input. Translating edits takes
one pass over the supplied dictionary. Evaluation and result retention
costs depend on the engine. The builder discovers no edits automatically.

Run `python3 -B check.py` here with Python 3.10+ for focused checks and
120 deterministic generated graphs, each with 20 frames.
