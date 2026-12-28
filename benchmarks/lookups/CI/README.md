# Differential audit for range minima

Pass a factory to `audit.exercise(make)`. Each `make(spec)` receives a tuple of 1 to `2**31` signed integers in `[-10**9, 10**9]`. Its engine accepts a tuple of half-open intervals `(left, right)` with `0 <= left <= right <= len(spec)`. For each interval, return the minimum and its first zero-based index in the original array, or `(None, None)` for an empty interval. Keep order and duplicates. Both tuple levels and all integers must have their exact built-in types.

```python
from audit import exercise
from engine import make

engine = make((8, -2, -2, 5))
assert engine.apply(((1, 3), (2, 4), (4, 4), (1, 3))) == (
    (-2, 1), (-2, 2), (None, None), (-2, 1)
)
assert engine.apply(()) == ()
print(exercise(make))
```

The oracle scans left to right and changes its winning index only on a strict decrease. A mismatch raises `AssertionError` with the case, engine and call number. Engine exceptions propagate. A successful run returns counts of engines, requests, intervals, empty requests, empty intervals, intervals with multiple minima and saved reply checks. Rechecking a saved reply adds no requests.

- Every array of lengths 1 through 4 over `{-1, 0, 1}` gets every valid interval.
- Monotone, constant and periodic arrays with repeated extreme minima probe lengths at and adjacent to powers of two through 4096. Queries cross aligned cuts and the final partial block.
- Local random streams seeded with 1 and 2 supply dense ties, wide signed values, varying batch sizes and longer sequences. Trials alternate engines, replay requests in different orders and repeat equal requests in fresh tuples. A third engine shares the first spec. Selected replies are checked after replay, after dropping the first engine and after dropping all three.

Excluding engine costs, work is linear in total spec lengths, request and interval counts, and summed interval lengths. Extra live space is `O(N + B)` for maximum spec length `N` and batch size `B`. The audit keeps at most six saved replies per trial. The largest tested spec has 4,106 items and the largest batch has 80 intervals. The audit cannot prove correctness at all sizes, force engine destruction or detect internal resource leaks.

## Replay

Run `python3 -B check.py` from this directory with CPython 3.10 or later. The standalone check validates the generated inputs, compares against a separate slice-based implementation using `min` and `index`, and requires rejection of 16 faulty implementations. No candidate engine or external dependencies are needed for this check.
