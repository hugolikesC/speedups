# Reuse answers to nested questions

Use `NestedQueries` when the same questions recur after edits and the work
depends on values discovered along the way. Supply a function that computes
one answer. The engine tracks the inputs it uses, including those used by
other questions it asks.

The [optional native engine](fastqueries.md) can run the same checked
calculation with an explicit local build.

Here two suppliers start at the same price. Changing the chosen supplier
still changes which price the quote depends on.

```python
from speedups.nested import NestedQueries

def quote(q, read, ask):
    if q < 3:
        return read(q)           # two prices and the supplier selector
    return ask(ask(2))           # question 3 asks which price to use

prices = NestedQueries((700, 700, 0), 4, quote)
assert prices.apply({}, (3,)) == (700,)
assert prices.apply({2: 1}, (3,)) == (700,)
assert prices.apply({1: 810}, ()) == ()
assert prices.apply({}, (3, 0, 3)) == (810, 700, 810)
prices.clear()
assert prices.apply({}, (3,)) == (810,)
```

## Contract

- `NestedQueries(initial, count, compute, *, trusted=False)` takes a tuple
  of input values, a nonnegative integer number of questions and a callable.
  Each input and answer is an integer in `[-10**18, 10**18]`, a string,
  bytes or `None`. Use exact built-in types throughout. Booleans and
  subclasses are excluded. The `trusted` flag itself must be a bool.
- `apply(edits, requests)` takes a dictionary of replacement inputs keyed by
  input index and a tuple of question numbers. Indices are integers from
  zero up to, excluding, `len(initial)` for inputs and `count` for questions.
  All replacements take effect before any answer. The returned tuple
  follows the request order, including duplicates. Empty requests still
  commit edits.
- `compute(q, read, ask)` must return a deterministic scalar. Its only
  changing inputs come from `read(i)` and `ask(child)`. Each child must be
  strictly smaller than `q`. Each live dependency path can contain at most
  24 questions including the root and any cached children. Different calls
  may follow different paths. Design the function to succeed for all
  reachable inputs. Avoid side effects and comparisons by object identity.
  A cached answer can skip a call entirely.
- Use the callbacks only during their computation. Never store them, catch
  their errors or mutate the edits during a call. Use one caller at a time
  per engine. Calling `apply` or `clear` again inside `compute` raises
  `RuntimeError`. Separate instances have independent state.
- `clear()` drops all cached results and tracking data. The next call
  rebuilds the tables with the current inputs.

## Checks and recovery

By default, wrong types raise `TypeError`, invalid indices raise `IndexError`,
and invalid integer magnitudes, negative counts, illegal child order or
excessive depth raise `ValueError`. The engine validates the whole batch
before committing edits. A rejected batch leaves inputs and cache intact.
If computation raises, the edits are already committed and the cache is
discarded. Correct the problem, then call `apply({}, requests)` to retry
or supply further edits. An external interruption during the edit loop can
leave a partially updated input vector.

Use `trusted=True` only when your caller already enforces every rule.
Construction still checks the initial types, inputs and count. This option
skips batch and callback checks, including index, scalar, order and depth
checks. Invalid inputs can silently yield wrong answers. Both modes use
the same cache, reentry guard and recovery on escaping computation errors.
Neither can verify purity or independence from hidden state.

## Cost and limits

The [underlying algorithm](../benchmarks/requests/F/README.md) tracks a
mask of all input reads for each answer, including reads behind cached child
answers. A mask disjoint from all changes since validation allows reuse.
It tracks at most 12 recent groups of changes and folds larger input sets
onto 1,024 bits. Older groups and bit collisions can cause extra evaluations.

Storage and setup are linear in inputs plus possible questions, apart from
scalar contents. Sparse updates pay for edits, requests and the work reached
on misses. Broad updates can switch to a temporary per-batch memo, scanning
all slots and copying a question-sized table on a changed, requested batch.
The engine retains a bounded number of entries per question across updates.
Even an unchanged answer can need recomputation when its inputs change.
Cheap calculations, few repeated requests and large edits may favor a
fresh computation per batch. Compare both approaches on your actual stream.

In the [comparison with fast direct controls](../benchmarks/requests/transfer/RESULTS.md),
the default checked mode lost on total time in all three groups. The
trusted mode saved about 15% on the 22 new streams with CPython 3.13,
winning 11 of 22. All eleven custom programs beat both modes on both
seeds. Choose this interface for workloads with expensive repeated
questions and an actual need for dynamic dependencies. Stay with checked
mode unless another layer already enforces all of the requirements.
