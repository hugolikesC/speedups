# Weighted transition baselines

`Whole(spec)` and `Basic(spec)` each construct an independent engine. Pass
`spec = (nexts, costs)`, two immutable tables of S tuple rows and M columns
(1–4096 states, 1–256 symbols). For each `(symbol, count)` in order,
`engine.apply((start, runs))` repeats the following step exactly `count` times
in effect. Add `costs[state][symbol]` to the total, then move to
`nexts[state][symbol]`. Both lookups use the state before the step.

States and symbols are zero-based. Costs range from −10⁹ to 10⁹, and counts
from 0 to 2⁶³ − 1. Each call starts with total zero and returns the plain
integer pair `(final_state, total)`. An empty tuple of runs or all-zero counts
returns `(start, 0)`. Inputs are assumed valid.

```python
from controls import Whole, Basic

spec = (((1,), (2,), (1,)), ((10,), (-3,), (1,)))
request = (0, ((0, 4),))
assert Whole(spec).apply(request) == Basic(spec).apply(request) == (2, 5)
```

## Work per run of n steps

- **Whole** performs one direct update per step for n ≤ 1,000,000, covering
  every generated run. For longer runs, S steps guarantee entry into a cycle
  because S + 1 visited states include a repeat. It measures one full turn
  from there, multiplies its cost by the number of turns remaining, and walks
  the remainder. Work is O(1 + n) up to the cutoff and O(S) above it, with
  O(1) extra integer slots.
- **Basic** records the step index and total before each first visit in a
  fresh dictionary for each nonempty run. A repeat gives the period and
  signed cost by subtraction. Whole turns leave the state unchanged, so only
  the remainder needs direct updates. Expected work and auxiliary space are
  O(1 + min(n, S)) per run under standard dictionary assumptions.

Both engines retain only the input tables between calls. Neither expands the
runs into a sequence. The bounds count integer operations and slots. The
storage and arithmetic cost of exact totals grow with their bit length.

## Replay

Run `python3 -B check.py` from this directory using Python 3.10 or later.
The checks cover the direct cutoff, maximum table dimensions and counts,
interleaved instances, retained replies, and differential tests against
transition squaring with seeds 1 and 2.
