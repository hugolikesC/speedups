# Checking repeated state transitions

Run `python3 -B check.py` from this directory with CPython 3.10 or later.
Only the standard library is needed.

A spec is `(nexts, costs)`. Each table is a tuple of S rows of M entries,
with tuple rows, 1–4096 states and 1–256 symbols. Indices start at zero.
Each request `(start, runs)` starts with total zero. For each pair
`(symbol, count)` in the runs tuple, repeat the following step count times.
Add the current state's cost for that symbol, then move to its target.
All numbers are plain integers. Costs range from −10⁹ to 10⁹ and counts from
0 to 2⁶³ − 1. Empty runs and zero counts leave the state and total unchanged.

```python
from validate import reference, validate

spec = (((1,), (0,)), ((-7,), (4,)))
requests = [(0, ((0, 3),)), (1, ())]
assert reference(spec, requests) == [(1, -10), (1, 0)]

batch = [(0, ((0, 100_000), (0, 0)))] + [(1, ())] * 63
assert validate((spec, batch)) == [(0, -150_000)] + [(1, 0)] * 63
```

`validate((spec, requests))` requires exact built-in types, including a list
of 64–100 requests and tuples for all other containers. It checks all cells,
2–96 states, 1–16 symbols, at most 64 runs per request, at least two distinct starts,
both zero and positive counts, and 100,000–1,000,000 steps across the list.
It raises `ValueError` on invalid data before any replay. Case names and
variation across seeds cannot be checked from one sample.

The validator steps through every repetition without building the expanded
sequence. For Q requests, R runs and N total steps, it takes
O(SM + Q + R + N) time and O(S) extra space excluding the Q replies.

`reference(spec, requests)` assumes valid inputs and accepts arbitrary batch
and run lengths. For a count c greater than S it records the remaining count
and subtotal at each visited state until a state repeats. Under a fixed symbol
that repeat begins another identical cycle. Differences between visits give
its length and signed cost. Whole cycles leave the state unchanged, so the
function adds their cost by multiplication and walks the remainder.
Short runs are replayed directly. Time is O(Q + R + Σ min(c, S)) in integer
operations with ordinary dictionary lookup, with O(S) temporary space per
active run. Neither function keeps data between calls. Totals use Python's
arbitrary-precision integers.
