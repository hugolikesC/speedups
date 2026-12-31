# Follow a deterministic workflow

Use `Accelerator.walk` when each state has one successor and leaving it adds a fixed signed amount. Ask for the destination and the exact total of those amounts after any number of steps up to 10¹⁵. One call can answer questions from different starting points. The solver keeps no information between calls.

```python
from speedups.accelerator import Accelerator

# State 0 enters a two-state cycle. A round trip costs −2 + 5 = 3.
nxt = (1, 2, 1)
cost = (7, -2, 5)
queries = ((0, 0), (0, 1), (0, 7), (2, 10**15), (0, 7))
out = Accelerator().walk(nxt, cost, queries)
assert out == ((0, 0), (1, 7), (1, 16), (2, 1500000000000000), (1, 16))
```

At zero steps no cost is paid. The first move from state zero pays seven and reaches state one. Three complete rounds bring the seven-step question back to state one with a total of sixteen. A question that starts at state two and takes 10¹⁵ steps makes 500 trillion full circuits. Repeated questions appear in their original positions.

## Inputs

* `nxt` is a tuple of 1 to 200,000 zero-based successor indices.
* `cost` is a tuple of the same length. Each signed cost is between −1,000,000 and 1,000,000 inclusive.
* `queries` is a tuple of at most 200,000 pairs `(start, steps)`. Each pair is a tuple. Start must be a state index. The number of steps is between zero and 10¹⁵ inclusive.

Use plain Python tuples and integers. Invalid inputs raise `ValueError`, including negative indices, lists, floats and booleans. The output is a tuple of `(destination, total)` pairs. Totals use arbitrary precision. A cost belongs to the state you **leave**. Use `from speedups.walk import walk` for the same calculation without constructing an accelerator.

## What the call costs

Every public call checks the input, even when the question count is zero. Group related questions together to share that scan and reuse paths. A single question uses widening windows to skip cycles with constant extra space. For batches the solver may record paths, prefix sums and jumps between paths, using space linear in the number of states and answers. Paths that merge can share the same remaining work. Expected time is O(n + m log(n + 1)) for n states and m queries under the stated integer bounds.

For an independent answer use `Accelerator(strategy="direct")`. It doubles transitions a level at a time, composing powers of two to answer each question without simulating all the steps. Use `Accelerator(verify=True)` to check the two methods agree.

On one Mac the [calculation study](../benchmarks/accelerator/workflow-steps/SUMMARY.md) found substantial gains on long batches, while all the shortest direct loops won. The study timed the solver after input validation. Disk access, import and validation cost extra. For a few steps, a loop over a graph you already trust can be less expensive. Use [repeating schedules](periodic.md) instead when the state consists of counters updated by fixed affine formulas.
