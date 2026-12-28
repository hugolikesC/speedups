# First matches in editable sequences

Run `python3 -B check.py` with Python 3.10 or later. The checks compare complete answer streams against immutable replay, including 34,398 binary splice/undo pairs, 120 mixed streams, suffix invalidations and the four jobs on seeds 1 and 2.

```python
from trial import direct, strong, optimized

job = ('marker', b'abc', b'aXbc...abc', ((1, 2, b''), (1, 1, b'X')))
print(optimized(job))  # (7, 0, 7)
assert direct(job) == strong(job) == optimized(job)
```

Each job contains an operation, key, initial sequence and ordered edits. The splice `(lo, hi, block)` replaces the current half-open slice with the given block. Bounds must be valid nonnegative indices. The output tuple gives the first matching start initially and after every edit, using −1 for absence. Deleting X above creates a match across a seam. Restoring X reveals the original match.

| Operation | Initial data and replacement blocks | Match |
|---|---|---|
| `marker` | Bytes of editable text | Exact nonempty byte string |
| `vacancy` | Tuples of integer bin owners | Owner equals the vacancy code |
| `jump` | Tuples of integer pressure readings | Adjacent absolute difference at least the given limit |

`cases(seed)` supplies a task list, bin reassignments, pressure corrections and a second pressure stream that introduces two early alarms and removes them in reverse order.

## Strategies

All three copy the initial input to a mutable buffer, apply the same splices online and use the same range searches, including native byte search and list indexing.

* `direct` searches from the beginning after every edit.
* `strong` indexes the first hit per aligned block of starts, initially about 32 blocks with a minimum size of 16. Searches include enough overlap to finish a match. Same-length updates refresh affected blocks, maintaining the minimum and reducing over all heads only when the winner gets worse. Length changes rebuild the affected suffix of the index.
* `optimized` keeps the global first hit and optionally the first hit from one later boundary onward. Either hit can record absence. The extra answer lets a temporary earlier match disappear without necessarily searching the entire suffix again.

For width w the first possibly changed start is `a = max(0, lo - w + 1)`. A hit before a survives. Starts at or beyond the new block end correspond exactly to old starts at or beyond hi. Thus a surviving suffix hit shifts by the length difference. Search only the intervening starts, extending the element range by w − 1 on the right. If an earlier hit appears, keep the translated suffix answer as backup.

If the winner is disturbed, a usable backup certifies starts from the later of hi and its old boundary. Include any gap before that boundary in the search. Fall back to searching from a to the end if neither answer suffices. Edits after the winner may repair or discard the backup. This reasoning requires a fixed, position-independent local predicate and complete splice notifications.

## Costs and limits

For length n all versions pay for buffer creation, edits (including possible linear suffix moves) and one output per revision. Direct can search n starts each time. For B blocks the index stores B heads and can rebuild or reduce all B. The optimized method uses constant auxiliary index space and at most one search per edit. A local search covers at most the inserted length plus w − 1 starts. Bridging gaps or losing the winner can cost a full scan. The two-alarm stream can exhaust the backup repeatedly, favoring the block index. For short buffers or early hits, direct search can avoid more bookkeeping. Native searches may skip candidate positions.
