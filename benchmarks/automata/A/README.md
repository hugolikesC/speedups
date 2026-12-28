# Repairing a finite-state scan after byte edits

`make(initial, scan, merge, step, states)` returns an independent scanner.
`value()` reads the pair of final state and total score. `replace(a, b, data)`
replaces bytes in the current half-open range `[a, b)` and returns the new
whole-document pair. This implementation uses only `step(data, state)`. A
step starts with score zero, adds the source state's signed cost for each
byte, and follows the byte's transition.

## Example

This machine counts runs of spaces. State 1 means the previous byte was a
space. Every other byte ends a run.

```python
from engine import make

def step(data, state):
    count = 0
    for byte in data:
        inside = int(byte == 32)
        count += inside and not state
        state = inside
    return state, count

def scan(data):
    return tuple(step(data, s) for s in range(2))

def merge(left, right):
    return tuple((right[s][0], k + right[s][1]) for s, k in left)

text = make(b"a  b c", scan, merge, step, 2)
assert text.value() == (0, 2)
assert text.replace(3, 4, b" ") == (0, 1)
assert text.replace(5, 6, b" ") == (1, 1)
```

## Repair rule

A block holds its own bytes. Its checkpoint records the outgoing state and
the block's contribution to the score. The input state comes from the previous
checkpoint or zero. Changing one block changes the total by its new score
minus its old score. If the outgoing state differs, repair the next block.
Always apply the score correction **before** testing for equal states.

At a matching boundary the remaining bytes and their incoming state are
unchanged. Determinism makes every remaining contribution identical, even
when the total score changed. Equal scores alone give no such guarantee.
For a wide cut the same argument applies after subtracting the old boundary
pages and adding the replacement pages. Offsets in the suffix may have moved.

Blocks target 512 bytes and hold 256 to 768, except a sole short or empty
block. A page normally groups 8 to 24 blocks, targeting 16. A resize that
does not fit repacks the cut fragments and inserted bytes, borrowing a block
or page when needed. Exact matching ends can be trimmed up to block boundaries.
An append that fits can start directly from the preceding checkpoint. For
one state, a small edit can subtract the removed bytes' score and add the
inserted bytes' score.

Changed entry states allocate alternate results on demand. A surviving
unchanged block is evaluated at most once per entry state. An unchanged
page also keeps its checkpoint paths by entry state. A hit switches paths
without walking the individual blocks. Replacing bytes drops the affected
caches. The engine retains no old document versions.

## Costs and limits

Setup passes the original bytes to `step` once in blocks. `value()` is
constant time. For `P` pages, binary search finds a cut in `O(log(P + 1))`.
One shared offset adjusts page ends beyond the most recent resize. Moving
this boundary can take work proportional to the number of intervening pages.
Repeated resizes within a page keep the adjustment local. Changing the page
count can shift `O(P)` list entries. Deleted records also need releasing.

Packing and comparing an insertion of `m` bytes costs `O(m + 768)` byte
work. Repair visits changed blocks and the suffix up to synchronization.
In the worst case a changed state persists to the end, requiring a full
scan on a cold path or one visit per intact cached page on a warm path.
Total bytes sent to `step` per edit never exceed the revised length. With
`N` bytes, `B` blocks and `s` states, storage is `O(N + sB)`, including the
lazy caches. Large replacements can need temporary space proportional to
the insertion. Cheap direct scans, tiny documents, dense edits and many
new entry states can outweigh reuse. Inputs must satisfy the sequential
scanner contract, with 1 to 16 states and deterministic callbacks.

## Checks

Run `python3 -B check.py` with Python 3.10+ and the standard library. The
checks compare interleaved binary edits with full table walks, verify page
offsets and checkpoints, retain answers, and check acyclic release on CPython.
In the included 65,536-byte example a score-only change evaluates 512 bytes.
A toggle followed by a reset across a page boundary evaluates 1,024 bytes.
Without a reset the first toggle evaluates all 65,536 bytes. Repeating
either direction then evaluates 512 bytes using the cached paths. These
counts measure callback input, leaving Python overhead and elapsed time open.
