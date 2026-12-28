# Snapshot scan controls

Construct `Whole(scan, merge)` or `Positional(scan, merge)` and call
`apply(data)` with each complete `bytes` snapshot in sequence. The result
equals `scan(data)`. Both callbacks must be deterministic and satisfy
`merge(scan(a), scan(b)) == scan(a + b)` for all byte strings. Summaries
must be immutable and may be `None`.

```python
from controls import Positional, Whole

for control in (Whole, Positional):
    engine = control(lambda data: data.count(b"x"), int.__add__)
    prefix = b"x" * 4096
    assert engine.apply(prefix + b"y") == 4096
    assert engine.apply(prefix + b"x") == 4097
    assert engine.apply(b"") == 0
```

- `Whole` calls `scan` once per snapshot, even for duplicates. It keeps no
  snapshot state and adds constant time and space outside the callback.
- `Positional` splits from offset zero every 4096 bytes. It reuses a summary
  only if the entire block at that index in the preceding snapshot matches
  exactly, including the length of a partial last block. It scans each miss
  once and folds summaries left to right. Each merge therefore extends the
  summary of the preceding prefix. Empty input clears the cache and calls
  `scan(b"")`.

For a nonempty snapshot of *n* bytes in *k* blocks after *p* previous
blocks, positional slicing, comparisons and bookkeeping take O(*n* + *p*)
time, excluding callbacks and summary destruction. It always performs
*k* − 1 merges. The cache holds the current bytes and one summary per
block. The old cache can coexist with the new one during an update.
Insertions can shift all later blocks, and merging growing prefixes can
be expensive even when every block matches.

Run `python3 -B check.py` from this directory with CPython 3.10 or later.
