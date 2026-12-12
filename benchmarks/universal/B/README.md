# Reusing answers in a fresh batch

`candidate.run(fn, items, key=None)` returns `(answers, calls)`. The list of
answers has the same values in the same order as `[fn(x) for x in items]`.
The integer counts actual calls to `fn`, including any repeated work used
to make a decision. An empty list returns `([], 0)`.

Use an ordinary list and a deterministic, pure callback with immutable,
shareable answers. The item itself must be a stable dictionary key unless a
pure, total projection supplies one. Equal keys must make the callback's
answers interchangeable. A projected item can be unhashable.

```python
from candidate import run

rows = [["12", "first"], ["7", "second"], ["12", "third"]]
answers, calls = run(lambda row: int(row[0]), rows, key=lambda row: row[0])
assert answers == [12, 7, 12]
assert 2 <= calls <= 3
```

## How it works

Batches below eight items run directly. For larger ones, one or three real
calls estimate the cost of the callback. Cheap work continues directly,
skipping even the projection. Otherwise a dictionary stores those first
answers and groups the remaining positions as they arrive. A lookup emits
the answer into the output, avoiding separate lists of positions and a second
pass through them.

With no projection, `map` drives dictionary lookups and only misses enter
the Python miss handler. With a projection, the code binds the original item
before looking up its key. The dictionary's factory uses that item on a miss.
These operations are local to a single invocation.

Every miss adds one entry and one call. Any extra calls in the initial
sample are counted separately. If lookup is costly, early hashes are highly
concentrated or all keys remain distinct just beyond halfway, the rest runs
directly. Each such position adds one call. Hashes help choose a strategy,
while dictionary equality determines reuse. Callbacks always run in input
order on original items. Ordinary exceptions propagate immediately. A length
check catches `StopIteration` swallowed by `map` and raises `RuntimeError`.

## When it helps

Repeated, costly operations with inexpensive keys can save substantial work.
For `n` distinct keys the callback must run `n` times. Direct evaluation
can win there, on short batches, or when hashing or projection dominates.
Timing noise and changes in the mix of keys can mislead the policy, so
call counts and speed may vary. There is no guaranteed speedup.

The output holds `n` references. The dictionary holds one entry per distinct
key seen during reuse. Projected lookups also use a temporary block of up to
4096 answers. Dictionary operations take expected amortized constant time
apart from hashing and equality. Severe collisions can still cause quadratic
work.

## Check

With Python 3.10 or later, run `python3 -B check.py` from this directory.
The generated checks cover order, counts, first occurrences, collisions,
unhashable records, false values, exceptions, changing reuse and nested calls.
They make no timing assertions and require only the standard library.
