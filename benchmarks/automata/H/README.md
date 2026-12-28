# Editable finite-state scores

Run `python3 -B -bb -W error check.py` here using Python 3.10+ and the standard library. The checks use independent full table walks, interleaved editors, arbitrary binary data, signed cost extremes, persistent and converging states, and CPython reference release.

`make(initial, scan, merge, step, states)` accepts the three bound callbacks and uses only `step(data, state)`. A one-state scanner counting newlines illustrates the interface.

```python
from engine import make

def step(data, state):
    return 0, data.count(b"\n")

def scan(data):
    return (step(data, 0),)

def merge(left, right):
    return ((0, left[0][1] + right[0][1]),)

editor = make(b"a\nb", scan, merge, step, 1)
assert editor.value() == (0, 1)
assert editor.replace(2, 3, b"c\nd") == (0, 2)
```

With one state, each byte contributes independently. The editor subtracts the removed score or recomputes the smaller retained side, then adds the inserted score. It scans at most the insertion length plus the smaller of the removed and retained lengths. A reversed front buffer supports prepends. Resizing in the middle can still move a linear number of bytes.

For more states the editor starts with a single scan from zero. Large edited regions split on demand into pieces targeting 2 KiB with at most 512 new pieces per split. Whole replacements and heavy rewrites can revert to one direct scan. Appends start from the previous final state. Small edits can defer offset changes while staying in the same block.

Each block stores its active exit state and local score. After an edit, the editor adds local score differences and stops propagation when old and new states coincide. For unchanged blocks it caches only observed input states. Within a repeatedly edited block it can reuse a fixed prefix and suffix. Subtracting the prefix and old middle scores from the previous total determines one suffix score, with the old final state as its exit.

After a long propagation the editor caches suffix scores relative to a shared baseline. A hit adds the difference between two entries. The materialized path can stay at its previous state until a new entry or a move to another block requires synchronization.

Reading the result takes constant time. Local work includes copying the changed block and stepping uncached pieces. A jump can shift the block directory or replay cached states. New states can traverse the entire suffix. Worst-case work per edit is linear in old and new document lengths. Storage scales with current bytes plus up to 16 entries per block. Small inputs, frequent rewrites and low state reuse can favor direct scanning.
