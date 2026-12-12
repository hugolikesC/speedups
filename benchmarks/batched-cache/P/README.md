# Checking a batch cache by its next hit

A deterministic evaluator returns the same value after a cache miss as after a hit. Even two different IDs can give the same answer. [`audit(run)`](probe.py) checks which IDs actually reach the evaluator, including every key that should already have been evicted.

Run the self-tests here with Python 3.10 or later and the standard library.

```sh
python3 -B check.py
```

Pass a function with signature `run(evaluate, batches, max_entries)`. The examples below are the two positive controls from [check.py](check.py).

```python
from probe import audit
from check import strict, batched

print(audit(strict))
print(audit(batched))
```

A successful report contains `ok=True`, the capacities, probe counts, cold runs and total evaluator calls. A mismatch raises an exception. The counts include replaying prefixes and are unsuitable for performance comparisons.

## Recovering membership and order

A list models least recently used eviction one request at a time. After each batch the probe replays that prefix from an empty cache with fresh list copies. Each previously seen ID gets a separate replay ending in a one-item batch. A hit must make zero evaluator calls and a miss exactly one. Caller edits and reused input lists get separate trials.

Suppose the cache has capacity `K`, contains `r` IDs, and the target is at zero-based position `j` from oldest to newest. The first `K - r` fresh IDs fill vacancies. Another `j` evict only older IDs. The target must still hit. One more insertion must turn that hit into a miss. These two checks use separate cold replays so the first lookup cannot change the second. New IDs arrive both individually and together, always before the final lookup.

The audit covers 78 boundaries at capacities 1, 2, 3, 5, 16 and 64. Cases include permutations, short updates, duplicates, empty batches and the same overflowing sequence split across different boundaries. The self-tests distinguish all 206 possible ordered subsets of up to four of five IDs. Broken controls include a cache with two interior ranks swapped and a policy that calls the wrong ID without changing the answers or total call count.

## Scope

This checks **observable batch boundaries**. Multi-item batches must evaluate every distinct ID absent on entry. They may call it again after eviction. The strict control admits each miss in order. The batch control uses temporary storage proportional to capacity plus distinct batch IDs and can evaluate in reverse order.

A deliberate reevaluation of a singleton hit fails the test. Black-box observations cannot distinguish that from a missing entry, prove a memory limit during service, or expose hidden entries that never affect behavior. The probe also checks exact result types and order, fresh output lists, caller mutations and attempts to read ahead.
