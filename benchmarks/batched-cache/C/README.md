# Last occurrences and a bounded LRU cache

This is a **batch-scratch** policy. Each batch ends with exactly the IDs
and order that ordinary least recently used eviction would leave. During
the batch the policy can hold more than the configured number of results.

```python
from candidate import run

batches = [["a", "b"], ["c", "a"], []]
assert list(run(str.upper, iter(batches), 2)) == [["A", "B"], ["C", "A"], []]
```

Supply a positive integer capacity, plain lists of string IDs and a pure,
total evaluator returning a stable string, non-Boolean integer, bytes or
`None` for each ID. Calls on the reverse path follow descending order of
last use. The short path calls missing IDs in first-use order. Every output
is a fresh list in request order. Each run starts empty and consumes one
batch at a time.

## Why it works

Scan a batch backwards. The first time each ID appears in this scan
locates its last request. A dictionary built in this order ranks the
touched IDs from newest to oldest. Updating it with the previous cache
fills hits without moving them. Untouched entries follow in their previous
recency order whenever they could survive the cutoff. Fill the remaining
slots by evaluating each unseen ID once, gather answers in request order
with `itemgetter`, then keep the newest entries up to capacity.

For batches of at most 32 requests or no longer than the resident table,
the code instead moves each ID to the newest end of an oldest-first
dictionary. It postpones eviction until all requested values are available.
Switching to this path can cost a reversal of the resident table.

Both paths evaluate exactly the distinct requested IDs missing on entry.
In the example, ordinary LRU would evict `a` on seeing `c`, then recompute
`a`. Keeping it until the boundary saves that call. Both end the second
batch with `c` older than `a`.

## Costs and checks

With capacity K and N requests containing U distinct IDs, temporary
tables can cover K + U IDs. Gathering answers can also use O(N) temporary
references in addition to the required list. A long batch of unique IDs
saves no calls and pays for a second table. Short batches that already fit
can also lose to the standard library's LRU cache.

Run `python3 -B check.py` with Python 3.10 or newer. The checks simulate
ordinary LRU independently, probe eviction order, count actual calls and
verify that the caller can reuse inputs and edit or release returned lists.
