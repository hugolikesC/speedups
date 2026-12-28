# Editable bytes with cached prefixes and suffixes

After each splice, get a summary of the entire document. In this example
the summary gives its size and the first newline's byte offset, or −1 if
the document has no newline. Run the example from this directory with
Python 3.10 or later.

```python
from engine import make

def scan(data):
    return len(data), data.find(b"\n")

def merge(left, right):
    n, i = left
    m, j = right
    if i < 0 and j >= 0:
        i = n + j
    return n + m, i

editor = make(b"northsouth\n", scan, merge)
assert editor.value() == (11, 10)
assert editor.replace(5, 5, b"\n") == (12, 5)
assert editor.replace(0, 6, b"east ") == (11, 10)
assert editor.replace(0, 11, b"") == (0, -1)
```

`replace(start, stop, data)` uses current byte offsets and an exclusive
stop. Supply valid ranges and plain bytes. The callbacks must be pure,
total and deterministic, with immutable summaries and an associative
ordered merge satisfying `merge(scan(a), scan(b)) == scan(a + b)`.
The empty scan is the identity. The editor never tests a summary, even
for truth or equality. It supports `None` and unhashable callbacks.

## What changes on an edit

A flat list stores each block's bytes and local summary. Through the last
edited block each row also stores a prefix summary. Rows to its right
store suffix summaries. An edit within that block usually needs one scan
and at most two merges. A move converts the crossed rows to the opposite
direction, preserving left-to-right argument order. The editor joins the
surviving boundary fragments with the inserted bytes and rebalances that
region if needed. The folds on either side cover exactly the untouched
bytes, so associativity gives the same whole answer as a new scan.
`value()` returns it in constant time.

Successive insertions at the caret keep the summary before the caret and
the summary after it. Once those are ready, each insertion scans only the
new bytes and uses one or two merges. A bounded bytearray collects the
insertions without repeatedly copying the block. Moving away or filling
the block materializes the bytes. The editor restores the local summary
only if it needs to keep the block. A whole-document replacement can
also reuse complete matching blocks at either end via exact comparisons.

## Costs and limits

Construction chooses `g = max(512, ceil(length / 32))` and targets blocks
of `2g` bytes. It passes at most the document length to scan and makes
one fewer merge than the block count. Adjacent identical pieces share a
scan. Oversized blocks split, and fragments shorter than `g` absorb a
neighbor. Blocks hold `g` to `4g` bytes, except a sole block can be smaller.

During repartitioning the editor rebuilds if the new size exceeds `64g`
or falls below `8g` with `g > 512`. Local edits can cross those thresholds
without adding rows. There are at most 64 rows because adding rows always
checks the size bound. Raw byte storage is linear in the current length.
Each row has at most two live summaries, with the two caret summaries
taking the place of one row's pair during typing. The editor also retains
the current answer. These payloads can be large. Merging strings may copy
a whole prefix.

Distant jumps can visit every row, and a rebuild can scan the entire
result. Very cheap scans, costly merges or widespread changes can favor
whole rescans.

## Check

Run `python3 -B check.py` here, or pass the path to the script from
another directory. It checks opaque ordered summaries, retained replies,
interleaved editors, resizing, `None` and immediate release on CPython.

In the included 65,536-byte example with 128 one-byte insertions, setup
and edits used 145 scans receiving 73,857 bytes and 278 merges. The 129
whole scans would receive 8,462,400 bytes. A separate check resends all
65,536 bytes with one byte changed and verifies that only one 4,096-byte
block reaches scan. These counts exclude byte copying, comparisons and
the cost of the calls. They do not measure elapsed time.
