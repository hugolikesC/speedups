# Staged binary lifting for weighted runs

`engine.make((nexts, costs))` takes two immutable tuples of rows with the same
shape, up to 4096 states by 256 symbols. A step on symbol `b` in state `s`
adds the signed integer `costs[s][b]` and moves to `nexts[s][b]`. Both indices
are zero-based. Each `apply((start, runs))` begins at `start` with total zero.
It processes the tuple of `(symbol, count)` pairs in order and returns
`(final_state, total)`. Counts range from 0 through `2**63 - 1`.

```python
from engine import make

nexts = ((1, 0), (0, 0))
costs = ((3, -1), (-2, 4))
engine = make((nexts, costs))
assert engine.apply((0, ((0, 5), (1, 2)))) == (0, 8)
assert engine.apply((1, ())) == (1, 0)
```

A zero count does nothing. A single step reads the input directly. For larger
counts, each symbol gets levels for powers of two up to the highest bit needed
so far. If one level maps state `s` to `d[s]` with gain `g[s]`, two consecutive
copies reach `d[d[s]]` with gain `g[s] + g[d[s]]`. This constructs the next
level for every state. Taking the largest remaining power repeatedly consumes
one set bit per jump. Python integers preserve the exact sum.

For S states and M symbols, construction takes O(M) time and extra space.
With cached levels a request takes O(number of runs + total set bits) integer
operations. Each new level costs O(S), and removing a symbol from the FIFO
queue costs O(M). Adding to a very long total also depends on its bit length.

Each engine caches at most min(63SM, 524288) state entries plus O(M)
bookkeeping. When space runs out, it drops whole symbol tables in insertion
order. If the table being extended reaches the front, it moves to the back.
Even at maximum S there is room for 128 levels. Infrequent symbols can waste
preprocessing work, and cycling through more tables than fit can force
repeated rebuilds.

Run `python3 -B check.py` from this directory. The checks compare against
direct walks with cycle skipping and cover interleaved engines, saved replies,
power-of-two boundaries, extreme costs, eviction and seeds 1 and 2.
