# Weighted runs with lazy cycle detection

Call `engine.make((nexts, costs))` with two immutable S × M tuples of row
tuples. A request is `(start, runs)`, where `runs` is a tuple of
`(symbol, count)` pairs in execution order. For each step from state `s`
with symbol `b`, add `costs[s][b]` and move to `nexts[s][b]`. Each request
starts with total zero. The reply is `(final_state, exact_total)`.

States and symbols are zero-based. The input bounds are 1–4096 states,
1–256 symbols, integer costs from −10⁹ to 10⁹ and counts from 0 to 2⁶³−1.

```python
from engine import make

engine = make((((1,), (2,), (1,)), ((5,), (-2,), (3,))))
assert engine.apply((0, ((0, 6),))) == (2, 5)
assert engine.apply((1, ())) == (1, 0)
```

## How it works

Zero steps do nothing and single steps use the tables directly. For longer
runs, a per-symbol index maps encountered states to offsets in saved paths.
A path records the distinct states and the cumulative cost of reaching each.
It grows only as far as needed, stopping at the first repeated state. A
separate map of positions within that path distinguishes a true cycle from
a merge into a different cached path.

If step `k` returns to position `t`, the cycle has length `p = k - t` and
gain `g = prefix[k] - prefix[t]`, including the closing edge. Only the gain
and length need to be saved alongside the distinct positions. From offset
`i`, let `j = i + count`. For `j < k`, the cost is `prefix[j] - prefix[i]`.
Otherwise compute `q, r = divmod(j - t, p)`. Determinism makes every loop
identical, so the final position is `t + r` and the cost is
`q * g + prefix[t + r] - prefix[i]`. This subtraction also handles starts
inside the cycle. Integer sums are exact.

## Cost and limits

Construction takes O(M) time and space beyond the input. With average
dictionary access and unit-cost arithmetic, R runs take O(R + D) amortized
time, where D counts newly recorded path positions across all builds.
One run can discover at most S positions. A covered run takes O(1) work.
Very large accumulated totals also incur Python integer arithmetic costs.

The engine clears its entire index after an extension reaches 16,384 stored
positions. The last extension can add up to S positions. Extra space is
O(M + 16,384 + S), independent of request history. Intersecting paths can
duplicate work, and clearing the index can evict frequently used starts.

From this directory run `python3 -B check.py` with Python 3.10 or newer.
Checks use direct stepping for small counts and independent repeated
squaring or closed-form answers for large counts.
