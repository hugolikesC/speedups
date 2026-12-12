# How many permanent LRU slots match batch scratch?

Use `analyze(batches, k)` from `bounds.py` with a positive integer `k` and
one pass of request lists containing plain string IDs. Both caches start
empty. Repeated IDs have the same answer throughout the stream.

| Field | Meaning |
| --- | --- |
| `peak` | Largest number of distinct IDs in the incoming cache and current list combined |
| `required` | Smallest positive fixed LRU capacity making at most `calls` evaluations over the whole stream |
| `calls` | Evaluations with eviction delayed to list boundaries and `k` retained entries |
| `lru` | Ordinary LRU evaluations with `k` entries and immediate eviction |

For two lists each containing `a, b, c` in order and `k = 2`, scratch calls
four times. Ordinary LRU calls six times with two slots and three times
with three slots. The minimum is three, even though no size gives exactly
four calls. With no requests the minimum is one and all other fields are zero.

## Why the counts are exact

Keep one mark at the latest position of each ID. At a list boundary the
newest `k` marks give the incoming cache. Freeze the oldest allowed
position for this list. A key with an earlier mark or no mark needs a call.
After its first request its mark always clears the threshold. Each call
therefore adds one ID to the union that determines the peak.

On a repeat, the number of marks at or after the previous position is one
plus the number of distinct intervening IDs. This is the smallest ordinary
LRU capacity that hits on that request. Sum the histogram of these ranks
from smallest to largest until the hit count reaches the total requests
minus `calls`. Savings in one list can offset losses in another.

For a nonempty stream, `required` cannot exceed `peak`. On any scratch hit,
the ID and all intervening IDs belong to the incoming cache or this list.
Any intervening ID from before this list was more recent at entry than
the retained ID. Ordinary LRU at the peak therefore covers every scratch hit.

A reversed Fenwick tree counts marks without replaying requests. For `N`
requests and `B` lists the expected work is `O(B + N log(N + 1))` with
ordinary dictionary costs. The analyzer uses `O(N)` auxiliary space.
It counts calls and entries only. It does not run evaluators or measure
memory in bytes.

## Check

```sh
python3 -B check.py
```

The check uses explicit LRU caches, independent incoming sets, all batch
partitions of five requests over three IDs, and longer seeded examples.
