# One-pass dictionary reuse

`candidate.run(fn, items, key=None)` returns the ordered list of answers and the number of real calls to `fn`. It needs Python 3.10 or later and the standard library.

Use a list of inputs and a pure deterministic function with immutable, shareable answers. An item serves as its own dictionary key unless you supply a pure, total projection. Keys must be stable and equal keys must imply interchangeable answers. The callback always receives an original item.

```python
from candidate import run

rows = [["P12", 4], ["R07", 3], ["P12", 9]] * 64
values, calls = run(lambda row: int(row[0][1:]), rows, key=lambda row: row[0])
assert values == [12, 7, 12] * 64
assert 2 <= calls <= len(rows)
```

## How it decides

Small batches run directly. For longer lists, a timed first call can skip hashing altogether. Otherwise the selector starts a fresh dictionary and estimates callback cost from misses in the first eight positions. If too few misses give a useful estimate, it can time eight more positions directly.

For each subsequent block, the selector measures elapsed time and counts new entries. It compares estimated lookup and insertion costs with the value of the calls saved. Repeated losses shrink the next block or send the remaining items straight to the callback. The trial budget is about a tenth of estimated direct work. This heuristic cannot guarantee a latency bound.

One iterator advances throughout. Every dictionary entry came from a real call on a prior or current position. A miss evaluates that position once. A hit reuses its answer, including `None`. Unequal keys with the same hash remain distinct. Direct positions add one call each and never get replayed. Callback exceptions, including `StopIteration`, propagate before any later position is processed.

## Limits and checks

Repeated expensive work can benefit. Cheap functions, expensive projections, collisions and few repeats can make indexing slower. A misleading prefix can hide later reuse. Timing noise can change call counts while preserving the answers. The cache lasts one batch, can grow to one entry per distinct key and uses additional memory alongside the output.

Run `python3 -B check.py` here. It checks generated inputs, original object identity, first occurrences, call order, counts and exceptions. A simulated clock also exercises direct execution, sustained reuse and a switch back to direct execution. Those tests check decisions and results without making speed claims.
