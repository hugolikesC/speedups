# Weighted runs on functional graphs

`make((nexts, costs))` accepts two immutable tuples of S rows with M integer
entries per row (1–4096 states, 1–256 symbols). From state `s`, symbol `b`
adds `costs[s][b]` (−10⁹ to 10⁹) and moves to `nexts[s][b]`. Indices start
at zero. Each `apply((start, runs))` starts with total zero and processes
the tuple of `(symbol, count)` pairs in order. Counts range from 0 through
2⁶³−1. The reply is `(final_state, exact_total)`.

```python
from engine import make

e = make((((1,), (2,), (1,)), ((4,), (-2,), (5,))))
assert e.apply((0, ((0, 6),))) == (2, 8)
assert e.apply((1, ())) == (1, 0)
```

## Index and lookup

Each symbol defines a graph with one outgoing edge per state. Counts zero
and one bypass the index. For a missing state, follow edges until reaching
an indexed state or a repeat. A repeat reveals a cycle. In traversal order
store its states in `C` and the costs of the first `i` edges in `P[i]`,
including `P[0] = 0` and the full lap cost `P[-1]`.

Walk the remaining path backward. For a state at distance `d` from its
cycle entry `C[j]` with cost `t` to that entry, store `d`, `shift = j - d`
and `bias = t - P[j]`. For a run of length `n` there are two cases.

- If `n >= d`, compute `q, r = divmod(n + shift, len(C))`. The endpoint
  is `C[r]` and the run costs `bias + q * P[-1] + P[r]`.
- Otherwise the endpoint is at depth `d - n` on the same tail. Subtract
  its bias from the starting bias. The common cycle prefix cancels.

The tail index stores state IDs by depth minus one in blocks of 64.
A branch shares whole blocks through its join, copies any partial block
up to that join, then appends its own states. Earlier branches stay intact.

## Bounds and replay

Construction takes O(M) time and space. An indexed run takes O(1) lookups
and arithmetic operations. Integer costs accumulate exactly, so arithmetic
cost depends on operand size. A new trace visiting k unknown states takes
O(k) expected work plus copying at most 63 block references and 63 state IDs
under the state limit. Allocating or evicting a symbol table can take O(S)
work. Even a short cold run can trace all S states.

The first-in, first-out cache holds at most `min(M, 16384 // S)` tables,
each using O(S) space under these limits. Cycling through more symbols
can force repeated builds. Temporary trace space is O(S).

Run `python3 -B check.py` from this directory with Python 3.10 or later.
The checks compare against direct stepping, independent repeated squaring
and closed-form answers for large graphs.
