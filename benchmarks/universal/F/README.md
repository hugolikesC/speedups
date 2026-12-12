# Exact reuse in an ordered batch

`candidate.run(fn, items, key=None)` returns a list in input order and the exact number of calls to `fn`. Use Python 3.10 or later. Only the standard library is required.

```python
from candidate import run

rows = [{"code": i % 37} for i in range(1500)]
answers, calls = run(lambda r: f"{r['code']:05d}", rows, key=lambda r: r["code"])
assert answers == [f"{row['code']:05d}" for row in rows]
assert 37 <= calls <= len(rows)
```

## Contract

Supply an ordinary list and a pure deterministic function with immutable, shareable results. Items must be stable dictionary keys unless a pure total projection supplies the keys. Equal keys must guarantee interchangeable answers. Hash collisions alone establish nothing.

Every first occurrence is evaluated on the original item. Later occurrences may be recomputed. Calls stay in input order, at most once per position. Callback errors propagate. A callback that raises `StopIteration` may surface as `RuntimeError`. No state carries into the next batch.

## How it chooses

A short timed prefix contributes to the returned answers. Its cost and observed repetition guide the choice among direct evaluation, a dictionary, adjacent groups and repeated sequences. Timings can change the call count. They never justify reusing a result.

For a proposed lag, each copied position must match the key one lag earlier. The compared regions may overlap because repeatedly stepping back reaches a completed answer. With a projection, the comparison uses only projected keys and stops at the first mismatch. Equal run widths suggest a possible stride. Every block still has to pass an equality check. A failed prediction resumes at the first unresolved position.

Repeated patterns can avoid both callback work and per-item dictionary lookups. For tiny calls, costly comparisons, changing patterns or mostly unique inputs the extra checks can lose to a direct comprehension. Distant or irregular duplicates can favor an ordinary dictionary. Adverse hash collisions can be costly. The result list, table and temporary slices can use linear space. There is no guarantee of a speedup.

## Check

Run `python3 -B check.py` here with assertions enabled. Generated cases cover projected records, false-valued answers, equal and colliding keys, changes in order, call counts, first occurrences and exception boundaries.
