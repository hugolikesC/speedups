# Switching between direct calls and reuse within a batch

A repeated, expensive operation can justify a dictionary lookup. For a cheap operation on a large, unique key, computing the hash can cost more than computing the answer. `run` measures short blocks and can switch strategies as the batch changes.

```python
from candidate import run

rows = [{"name": "rose"}, {"name": "IRIS"}, {"name": "rose"}]
answers, calls = run(lambda row: row["name"].upper(), rows,
                     key=lambda row: row["name"])
assert answers == ["ROSE", "IRIS", "ROSE"]
assert 2 <= calls <= 3
```

In `run(fn, items, key=None)`, pass a pure deterministic callback, a list and optionally a pure, total key function. With no projection, items serve as keys. Keys must have stable hashing and equality. Equal keys must guarantee interchangeable immutable results. The callback receives an original item. The projection can be evaluated more than once.

## How it works

A short prefix estimates callback cost. Direct blocks periodically try reuse. A promising trial can index previously computed answers without repeating the callback. Indexing proceeds in small timed steps in case earlier keys are expensive. A block of hits permits bulk lookups until the first miss. A cost increase can trigger a fresh four-position sample. Repeated misses space out further probes.

Each output comes from its own callback or an equal key that already has an answer. A private sentinel distinguishes a miss from a cached `None`. Only first-time insertions within a reuse block count as calls there. Direct calls are counted separately. The first occurrence always runs, and callbacks follow input order. Ordinary exceptions propagate. A `StopIteration` that would truncate a bulk operation raises `RuntimeError`.

The dictionary is local to one call and can grow to the number of distinct keys. Clock noise can change the strategy and call count. Very short phases, abrupt changes in hashing cost, or many collisions can make adaptation slower.

## Local comparison

Run `python3 -B check.py` with Python 3.10+ and the standard library. The checks cover collisions, unhashable records, repeated and equal keys, unchanged inputs, exception boundaries, original object identity and exact callback counts.

One generated workload asks for payload sizes. It parses 800 JSON headers with 20 distinct values and reads the lengths of 1,200 unique 2 KiB packets. The first three rows use the same records in different orders. Each method gets fresh inputs. Seven shuffled rounds time the full call, including setup and ordered output. Input generation and verification are excluded. All timings below are sample medians in microseconds. The fixed reuse methods use `dict.get` and a dictionary subclass with `__missing__`.

| Input order | Direct | Get | Lookup | Adaptive | Adaptive calls |
| --- | ---: | ---: | ---: | ---: | ---: |
| Headers first | 831.8 | 864.8 | 883.2 | 142.9 | 1,220 |
| Packets first | 824.5 | 861.8 | 884.3 | 161.2 | 1,248 |
| Shuffled | 847.8 | 872.2 | 895.0 | 955.5 | 1,602 |
| Headers only | 776.8 | 62.0 | 49.8 | 58.1 | 20 |
| Packets only | 50.8 | 793.8 | 828.0 | 76.7 | 1,200 |

The grouped batches ran **5.82× and 5.11× faster** than the fastest fixed method in this comparison. Shuffling the very same inputs made adaptation **13% slower** than direct execution. Both uniform controls also favored a fixed strategy. The timings use whole items as keys. Projection costs can change the result.
