# Try a source's last failed check first

A stream can mix records from many producers. An individual producer may
keep violating the same rule while other producers violate different rules.
A failed check gives a cheap prediction for the next record from that source.

## Contract

`direct`, `strong` and `optimized` each take `(operation, rules, rows)` and
return a tuple of Booleans, one per row in input order. Rows are
`(integer_source_id, item)` pairs. Rules and rows are tuples.

| Operation | Rules and item | A row passes when |
|---|---|---|
| `message` | ASCII phrases and an ASCII message | No phrase occurs as a substring |
| `point` | Integer triples (a, b, c) and an integer point (x, y) | Every a·x + b·y ≤ c |
| `demand` | Integer capacities and an equally long tuple of demands | Every demand is at most its capacity |

An empty rule set passes every row. The checks must be independently
callable, deterministic, free of side effects and defined for every row.
The observable answer is whether all checks passed. A caller requiring
the first error or a particular evaluation order cannot use this shortcut.

## Example

```python
from trial import optimized

rules = ("queued", "tile ready", "cache hit", "frame drawn")
rows = ((7, "frame drawn 9"), (2, "tile ready 4"), (7, "frame drawn 10"),
        (7, "operator note"))
assert optimized(("message", rules, rows * 10)) == (False, False, False, True) * 10
```

After the first two rows, source 7's next message tries `frame drawn` first.
The note misses that prediction, so all four phrases are checked.

## Methods and costs

* **Direct** scans until the first failure. Vector checks use
  `all(map(le, values, rules))`.
* **Strong** remembers the last failed check across all sources. This
  can skip most work within a burst without maintaining a table.
* **Optimized** keeps 128 hints indexed by the low seven bits of the
  source ID. Every hint is retested on the current item. On a miss the
  ordinary scan finds a failure or proves that the item passes. A failure
  updates the slot. Passing items leave it alone. Keys need no equality
  test because even an unrelated hint must prove rejection again.

Both predictors can cost at most one extra rule test per row. A hit
replaces the entire scan with one test. For n rows and k rules the worst
case is O(n(k + 1)) rule tests plus O(n) output space. Substring searches
also depend on message and phrase lengths. The table is created inside
each call. Slot selection, updates and final tuple construction are
included. Nothing is saved between calls.

Jobs with fewer than 32 rows or fewer than four rules use the direct
method. If at least 24 of the first 32 rows pass, the remaining rows use
direct checks. Those first
answers are retained. The cutoff can miss a subsequent change in traffic.
Unpredictable failures, frequent slot collisions and cheap early checks
can all make hint handling unprofitable.

## Reproduce

Run `python3 -B check.py` here on Python 3.10 or newer. The check compares
complete answers with an independent full scan, including collisions,
duplicates, empty inputs, boundary values and phase changes. It also
projects rule counts from the full truth tables. Those counts omit
bookkeeping and do not estimate elapsed time.

`cases(seed)` creates four 512-row jobs. The first three model recurring
log events, tracked positions near different map edges and workers with
persistent resource bottlenecks. These intentionally emphasize frequent
rejections. The fourth uses mostly compliant demands from many workers.
Source IDs are drawn independently of the failure patterns.
