# Totals under changing conditions

Two kinds of calculation can skip time that adds no new information. Use a conditional sum when a formula changes with the index. Use a load histogram when a list of events changes how many units are in use. Both return exact Python integers. They require no earlier job.

## A price that changes

```python
from speedups.accelerator import Accelerator

engine = Accelerator(verify=True)
source = "sum((x+1 if a*x*x+b*x+c<0 else 2) for x in range(n))"
params = {"n": 5, "a": 1, "b": 0, "c": -9}
assert engine.conditional_sum(source, params) == 10
```

For indices 0, 1 and 2, the quadratic is negative. They contribute 1, 2 and 3. At index 3 it is exactly zero. The last two positions each contribute 2. The method computes the exact points where the branch can change, then sums the polynomials on the intervals between them.

Use a single expression of the form `sum(EXPR for x in range(n))`. The restricted reader inspects syntax as data. It never evaluates the supplied source as Python code. Use one ASCII line up to 1,024 characters, ordinary spaces and a plain dictionary of 1 to 64 named integer parameters. Include every parameter exactly once and omit unused values. Names start with a letter and continue with ASCII letters, digits or underscores. Avoid Python keywords, the variable x and names of builtins in CPython 3.10 through 3.15. Standard site helpers such as help and quit are reserved even in isolated environments. The parameter n sets the exclusive upper bound from 0 through 10¹⁵ and is used only there.

The summand can contain x, parameter names, decimal integers, negative integer literals, parentheses, binary +, - and * and conditional expressions. Write each condition as `a*x*x + b*x + c OP 0` with three distinct parameter names, in that order. Use <, <=, ==, !=, >= or >. Coefficient magnitudes may reach 10³⁰. Linear and constant tests use a zero quadratic coefficient. Other parameters and literal magnitudes may reach one million. No attributes, lookups, powers, other calls or additional loops are allowed.

### Work directly with the expression

```python
expr = ("if", "<", 1, 0, -9, ("+", "x", 1), 2)
assert engine.piecewise_sum(5, expr) == 10
```

An expression is an integer, the string `"x"`, a tuple `(op, left, right)` or a tuple `("if", comparison, a, b, c, yes, no)`. Each arithmetic or conditional node has two child expressions. Include both branches when counting nodes. For either interface the tree has at most 95 nodes, depth 24 with leaves at depth one, and degree at most eight. Multiplication adds degrees. Other nodes keep the greater degree. A condition itself contributes no polynomial degree. Use plain built-in values. Both the typed interface and the source interface check their inputs before calculating, even for an empty range.

The [first-call measurements](../benchmarks/accelerator/piecewise/RESULTS.md) use an already formed expression and omit parsing and validation. For 200,000 positions, direct Python loops took 1,642 and 2,173 times as long on 24 reserved jobs. At eight positions the direct loops won all 24. The [separate checked comparison](../benchmarks/accelerator/conditional-sums/RESULTS.md) starts with a formula string and includes parsing, validation and a fresh engine. At 200,000 positions direct loops took 512 and 658 times as long. The two studies use different applications.

## Time at each load

```python
events = ((1, 5, 3), (4, 7, -4))
assert engine.load_histogram(8, events) == ((-4, 2), (-1, 1), (0, 2), (3, 3))
```

An event `(start, end, load)` adds a signed amount at start and removes it at end. Its interval includes start and excludes end. Supply a plain tuple of up to 200,000 events in any order. Use plain integers with 0 ≤ start ≤ end ≤ horizon ≤ 10¹⁵ and load magnitude at most one million. Duplicate events count separately. Empty intervals have no effect.

Each output pair gives an observed net load and the number of ticks at that load, sorted in increasing load order. Gaps contribute time at zero. A horizon of zero gives an empty tuple. The example spends one tick at minus one where both events overlap. Two useful checks are that all durations sum to eight and that all load times duration products sum to zero.

The method orders the events and counts time between changes. [Measurements on prepared inputs](../benchmarks/accelerator/event-load/RESULTS.md) compare endpoint sorting, grouping coincident changes and dense arrays. At 1,024 events in 200,000 ticks the direct application methods took 20.87 and 22.61 times as long. At four events in eight ticks, direct methods won 21 out of 24 jobs on both passes. Input validation and imports are additional costs.

## Check an answer independently

The default strategy uses the shortcut. With `verify=True` the engine also computes an independent answer by bisection and finite differences for formulas, or by sorting signed endpoints for event loads. With `strategy="direct"` these reference calculations provide the result on their own, including for large horizons. All three operations use the same Python implementation in the portable and platform wheels. Use `speedups.piecewise.conditional_sum`, `speedups.piecewise.piecewise_sum` or `speedups.event_load.load_histogram` for the standalone functions.
