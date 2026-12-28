# Adaptive weighted walks

`make((nexts, costs))` takes two immutable tables with S state rows and M
symbol columns (tuples of tuples, 1–4096 states, 1–256 symbols, zero-based).
`apply((start, runs))` processes a tuple of `(symbol, count)` pairs in order.
Each step from state s on symbol b adds `costs[s][b]` (an integer from
−10⁹ to 10⁹) and moves to `nexts[s][b]`. Counts range from 0 through 2⁶³−1.
Each call starts with total zero and returns the final state and exact total.
The engine reuses its index and per-symbol counters across sequential calls.

```python
from engine import make

walk = make((((1,), (2,), (1,)), ((7,), (-2,), (5,))))
assert walk.apply((0, ((0, 6),))) == (2, 11)
assert walk.apply((2, ())) == (2, 0)
```

## Choosing a method

Counts of at most two always step directly. Each unindexed symbol accumulates
`count - 2` for longer runs across starts and calls. When the sum reaches S,
index that symbol beginning with the current run. Earlier runs step directly,
each for at most S + 1 steps. The threshold is a heuristic. A single long run
can pay for an index that sees no reuse.

For an unseen start, follow successors until reaching a known state or
closing a cycle. Record each cycle once with prefix costs P, length L and
total G. Work backward along the tail. A state d steps from entering the
cycle at index e with cost C stores depth d, phase `e - d` and bias `C - P[e]`.
For n ≥ d, compute `q, i = divmod(n + phase, L)`. The destination is cycle
state i and the cost is `bias + q * G + P[i]`.

For n < d, descend to depth d − n and subtract the destination bias from
the starting bias. Each tail state has one shortcut. If the next two
shortcuts have equal lengths, combine both with the new edge. Otherwise,
use that edge alone. The resulting spans are of the form 2ᵏ − 1 and increase
except for a possible equal first pair. Take whole spans while they fit.
When one overshoots, a single step exposes two smaller equal spans. At
most one of those fits before descending again.

## Bounds and replay

Initialization takes O(M). Admission allocates S slots and at most S states
are indexed per residency. Indexed runs take O(1) for cycle arrivals or
O(log S) within a tail, plus O(1) per newly discovered state. These bounds
count integer operations. The cache holds at most 32,768 state slots.
FIFO eviction resets a symbol's counter. Cycling through too many symbols
can cost O(S) per run. Extra space is O(M + S + min(SM, 32768)) including
temporary storage, excluding the exact accumulator.

Run `python3 -B check.py` here with CPython 3.10 or later. The checks use
binary composition, a closed-form chain sum and interleaved engines.
