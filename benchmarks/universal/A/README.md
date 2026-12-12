# Weigh the work a cache can save

Two lists can contain exactly the same keys in the same order and still favor different strategies. If a repeated key represents a JSON parse, skipping it helps. If it returns an integer already in memory, the lookup can cost more than the call.

```python
from candidate import run

rows = [[3, 4], [6, 8], [3, 4]]
answers, calls = run(sum, rows, key=tuple)
assert answers == [7, 14, 7] and 2 <= calls <= 3
```

Pass a list and a pure deterministic function with immutable, shareable answers. The optional key function must be pure and total. Its result, or the item itself when omitted, must be a stable dictionary key. Equal keys must guarantee interchangeable results, including whether evaluation succeeds. The worker always receives an original item.

## Decision rule

Very short batches run directly. For longer batches, a quick first call can lead to a short direct sample. When testing reuse, the selector times lookup and projection separately from the first cached calculation for each key. A hit earns the measured cost of **that key**. The selector compares the sum of these estimates with lookup time. It also checks whether hits are much cheaper on average than misses. This helps prevent expensive unique work from making cheap repeats look valuable.

If repeats might arrive later, the selector can try a longer block. It watches for many misses, slow lookups and concentrated hashes. It can also resume caching after a rise in direct processing time. The thresholds are heuristics. Scheduling noise, expensive keys, collisions and changes in input order can hurt performance.

The input iterator advances once. A position either calls the worker or uses an earlier answer under its exact key. Every first occurrence runs. An answer can be `None`. Direct calls plus entries added to the table give the actual call count. Ordinary exceptions propagate. A callback raising `StopIteration` can surface as `RuntimeError` to prevent a truncated result. The table lasts one batch and can grow to the number of distinct keys.

## Check locally

Run `python3 -B check.py` with Python 3.10+ and the standard library. It checks values, call order, input identity, projections, hash collisions and exceptions. It then compares a list comprehension, an always-on dictionary and the selector on freshly generated batches of 3,072 items. Times include setup and output construction. Input generation and verification are outside the timer.

One local run gave these median milliseconds across seven shuffled rounds. The call count belongs to the selector’s median-time trial.

| Batch | Direct | Always cache | Selector | Calls |
|---|---:|---:|---:|---:|
| Repeated JSON | 1.351 | 0.222 | 0.281 | 1,559 |
| Repeated integers | 1.364 | 1.503 | 1.380 | 3,069 |
| Unique JSON | 2.496 | 2.739 | 2.807 | 3,072 |
| Repeated rows | 2.937 | 0.248 | 0.188 | 7 |
| List lengths | 0.033 | 0.302 | 0.046 | 3,072 |
| Cheap then expensive | 1.671 | 0.192 | 0.145 | 1,068 |

The first two batches share all 1,543 keys, every position and every expected answer. Only the location of the parsing work changes. Always caching won the first. Direct evaluation won the second and both negative controls. Results and call counts can vary between runs.
