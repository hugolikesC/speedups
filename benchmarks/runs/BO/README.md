# Differential audit for weighted runs

Run `python3 -B check.py` in this directory with CPython 3.10 or later.
To audit another implementation, pass its factory to `exercise` in place of
`Powers` in the example.

```python
from audit import exercise
from check import Powers

spec = (((1,), (0,)), ((5,), (-2,)))
print(Powers(spec).apply((0, ((0, 5), (0, 0)))))  # (1, 11)
print(exercise(Powers))
```

## Contract

`make((nexts, costs))` returns an independent engine. Each table is a tuple
of S rows of M integers, each row a tuple. S ranges from 1 to 4096 and M
from 1 to 256. States and symbols use zero-based indices. Costs range from
−10⁹ to 10⁹. Each `apply((start, runs))` starts at the given state with
zero total. For each `(symbol, count)` in the tuple of runs, repeat the
transition count times, charging the cost at the **source** state before
moving. Counts range from 0 to 2⁶³ − 1. Empty requests are legal.

`exercise(make)` raises `AssertionError` on a mismatch. It checks the exact
tuple type, length and both plain integer types before comparing the final
state and total. On success it returns counts of engines, requests, runs
and saved reply checks. The suite keeps up to seven original replies per
engine, replays an initial request on surviving engines and checks those
replies again after dropping each engine, including the last.

## Coverage and method

- All two-state unary maps with costs in {−1, 0, 1} and all two-state
  binary maps with one fixed cost table and every word of length 0–3.
- Power-of-two boundaries, maximum counts, consecutive identical symbols,
  signed cancellation, disconnected cycles and a 2049-step tail.
- Interleaved engines with different dimensions, shared tables and
  identical specs. Local `Random(1)` and `Random(2)` streams generate
  additional cases using integer scaling of `random()`.
- The suite checks 4096 states and 256 symbols separately to bound memory.
  It samples the input space and cannot establish correctness for every
  stream, cache policy or engine lifetime.

For a run of length k, the oracle records each state's first index and
prefix cost until completion or the first repeat. If index i repeats
index j, divide k − j by i − j. The quotient multiplies the cycle cost
and the remainder selects a prefix beyond j. This needs O(1 + min(k, S))
expected time and O(S) temporary space per run, counting integer arithmetic
as constant cost. No expanded stream is stored.

`check.py` independently composes powers of two for each requested symbol,
using at most O(63SM) table entries per engine. It also compares both
methods with 1,152 short direct simulations and requires rejection of 12
faulty implementations, including a shared spec, a stale reply, loss of
high bits and numerically equal values of the wrong type.
