# Bounded reuse for changing batches

`candidate.run(function, items)` maps a pure function over a tuple and
returns a plain tuple in the same order. The function must give equivalent
immutable results for equal inputs of the same eligible type. All state
belongs to this call.

## Deciding where to reuse

Small jobs go straight to `map`. Before any input comparison or hash,
larger jobs must pass a whole-tuple check for one exact type among
`int`, `str` and `bytes`. The check compares type objects by identity.
Mixed inputs, subclasses and other types receive one call per position.

The processor revisits the decision every 256 positions. An exact copy
of the last block reuses its answers. A constant block needs at most one
call. An existing dictionary can also serve a whole block with no misses.

After a miss, the middle key tests overlap with the preceding block and
the cache. A sample checks for internal repeats. When a boundary or middle
text value exceeds 256 characters or bytes, the internal test counts
equal values at two selected keys to avoid hashing a sample of long text.
These choices affect the work performed. Only exact equality permits
sharing a result.

If overlap appears after a stretch of new values, the processor can seed
the dictionary from the preceding block and its saved answers. It lists
distinct missing keys in encounter order. If these exceed three quarters
of the block length, it drops the cache and maps the block directly.
Otherwise it evaluates the missing keys once and gathers every position.
No callback runs during sampling or the tentative dictionary lookup.

## Storage and limits

The dictionary holds at most 3584 keys. If new entries would exceed that
limit, compaction keeps just the hits needed by the current block before
inserting its misses. Two blocks of 256 keys fit alongside that budget.
The output list and final tuple require linear space. Large strings,
large integers and callback results can still take substantial memory.

The type scan and block handling can outweigh cheap computations. A
sample can miss a repeated tail or favor a few repeated headers. Long
common prefixes can make equality costly. Evicted keys may be computed
again when requested later. Every invocation corresponds to an actual
input position, and distinct new keys retain their first-occurrence order.
Dictionary membership handles `False` and `None` results. A short map
result signals a callback's `StopIteration` and raises `RuntimeError`.
Other callback exceptions propagate.

Run `python3 -B -bb check.py` for order, type, transition, compaction,
collision and exception checks.
