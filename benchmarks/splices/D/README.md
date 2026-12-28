# Editable bytes with two summary stacks

Use `make(initial, scan, merge)` when a splice must return a summary of the
**whole** byte string. Offsets refer to the current bytes. For example, this
editor tracks the first six bytes, so the order of merges matters.

```python
from engine import make

def scan(data):
    return data[:6]

def merge(left, right):
    return (left + right)[:6]

editor = make(b"north|south", scan, merge)
assert editor.value() == b"north|"
assert editor.replace(0, 5, b"west") == b"west|s"
assert editor.replace(4, 5, b"") == b"westso"
```

Use plain bytes, valid half-open ranges and pure callbacks. Summaries must
be immutable. For every pair of byte strings, scanning their concatenation
must equal merging their summaries in order. The empty scan is the identity.
The editor assumes this contract and supports opaque results including
`None`. Callbacks must succeed and must not reenter the editor.

## How it works

A small window sits between two stacks. Each stack entry holds an AVL tree
of byte chunks, a cumulative byte count and the ordered summary up through
that entry. The top is closest to the window. The right stack prepends new
chunks to its aggregate. Combining the left aggregate, window and right
aggregate gives the answer cached for `value()`.

A nearby edit can leave both stacks alone. Repeated edits narrow the window
around the cursor, first with a 128-byte margin and then, for repeated
rewrites of the same range, down to the replacement where possible. A
small insertion at either edge can reuse the preceding window summary.

A jump transfers whole subtrees, cuts the boundary leaves and skips deleted
subtrees. Each stack has strictly decreasing tree heights from bottom to top
except for the last tree. Deferring that last join lets a return jump move
the same tree straight back. Before another push, shorter trees combine in
increasing height. The cost of AVL joins depends on the height difference,
so these differences telescope. A pop similarly sets aside the first tree
and joins it back just once. Neither direction needs a linear walk across
the intervening chunks.

## Costs and checks

Setup scans each byte once. Frozen leaves have 64 to 2,048 bytes. Only the
window can be smaller. A tiny window leaving the cursor joins a neighbor,
which can split once. A splice inserting `d` bytes scans at most
`d + 3*2048 + 64` bytes, covering the two cut leaves and a possible repair.
For `m` frozen leaves, new tree work and merge calls are bounded by
`O(log(m + 2) + 1 + d/2048)`. Dropping a large range can separately release
a linear number of nodes. The editor stores the current bytes and a linear
number of summary references. Callback costs and the sizes of summaries
are application dependent. Cheap full scans or costly merges can favor
rescanning.

Run `python3 -B check.py` with Python 3.10+. It compares ordered splices to
full scans, interleaves editors, keeps old replies and checks release.
The table gives **bytes scanned / scan calls / merge calls** from its two
counting checks. The three initial writes and the next 64 replace one byte
at offset 511. The last 32 writes alternate between the ends.

| Phase | 16,384-byte input | 262,144-byte input |
| --- | ---: | ---: |
| Setup | 16,384 / 9 / 8 | 262,144 / 129 / 128 |
| First 3 writes | 4,096 / 7 / 14 | 4,336 / 7 / 22 |
| Next 64 writes | 64 / 64 / 128 | 64 / 64 / 128 |
| 32 end jumps | 9,984 / 33 / 92 | 9,984 / 33 / 124 |

These counts describe callback work on those traces. They do not predict
elapsed time.
