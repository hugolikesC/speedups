# Fixed controls for batch mapping

Use Python 3.10 or later. Run `python3 -B check.py` in this directory. All three functions in [controls.py](controls.py) have the signature `method(fn, items, key=None)` and return an ordered list plus the number of actual calls to `fn`.

```python
from controls import bulk, compact, tight

items = [["Red", 4], ["BLUE", 6], ["red", 8]]
def key(item):
    return item[0].casefold()

def fn(item):
    return len(item[0].casefold())

assert tight(fn, items, key) == ([3, 4, 3], 3)
assert bulk(fn, items, key) == ([3, 4, 3], 2)
assert compact(fn, items, key) == ([3, 4, 3], 2)
```

Supply a list and a pure callback. The optional key is a pure, total function that returns a stable Python dictionary key. With no projection, the item itself is the key. Equal keys must imply interchangeable, safely shareable answers. A callback that needs to run for its side effects requires direct evaluation.

| Method | Policy | Main cost |
| --- | --- | --- |
| `tight` | Call once at every position, ignoring the key | Repeated computation |
| `bulk` | Remember each answer on the first lookup, using blocks of 512 | Dictionary and temporary blocks |
| `compact` | Group first representatives and expand answers in input order | Grouping pass and extra storage for projected positions |

The two grouping policies call `fn` on the first original item for each key in encounter order. `compact` may project the entire list before the first callback. Exceptions from `fn` propagate without evaluating later callbacks. All dictionaries are local to one invocation.

The [implementation notes](SUMMARY.md) explain the tradeoffs. The checks cover ordered identities, aliases, collisions, empty lists, scalar and tuple answers, block boundaries, nested invocations and failures. They do not time the implementations.
