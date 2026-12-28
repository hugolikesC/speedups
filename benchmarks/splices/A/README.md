# Whole-document summaries after byte edits

`make(initial, scan, merge)` builds a deterministic AVL rope. `value()` reads
the current summary. `replace(start, stop, data)` replaces the half-open byte
range `[start, stop)` and immediately returns the summary of the entire result.
Offsets refer to the document just before that edit.

## Example

Count CRLF pairs, including a pair split across two leaves. The first and last
bytes of each segment give `merge` enough information to count a pair at the
join. The empty segment contributes no bytes and no pairs.

```python
from engine import make

def scan(data):
    return data[:1], data[-1:], data.count(b"\r\n")

def merge(left, right):
    first, end, n = left
    start, last, m = right
    return first or start, last or end, n + m + int(end + start == b"\r\n")

text = make(b"x" * 767 + b"\rX" + b"y" * 767, scan, merge)
assert text.value()[2] == 0
assert text.replace(768, 769, b"\n")[2] == 1
assert text.replace(767, 768, b"")[2] == 0
```

Use plain `bytes`, valid offsets and pure, total callbacks with immutable
results. For all byte strings `x` and `y`, including empty strings, require
`merge(scan(x), scan(y)) == scan(x + y)`. The engine only stores, passes and
returns summaries. They may even be `None`. Calls are sequential, with no
callback reentry or recovery from callback exceptions.

## How it works

Leaves hold 256 to 1,024 bytes each. A single leaf can be shorter or empty.
Bulk construction splits by leaf count, targeting 768 bytes to leave room for
growth. Each branch stores its byte length, height and ordered summary. By
induction, merging the children's summaries gives the scan of the branch's
bytes. Rotations preserve that order, so commutativity is unnecessary.

* A fixed-width write compares the affected bytes and rescans only changed
  leaves. A byte-identical replacement makes zero callback calls.
* When a resize removes at least 1,024 bytes and inserts at least 1,024,
  the engine compares the old range with the incoming bytes from both ends.
  It trims disjoint exact matches ending at leaf boundaries. This can save
  scans when a caller sends the entire revised buffer for a local change.
* If a resize fits one leaf, the engine updates it and its ancestors in
  place. Otherwise it keeps whole subtrees on either side, packs the two
  cut fragments with the insertion and rejoins the pieces. An undersized
  middle takes one adjacent leaf if available. Only branches that survive
  rebalancing need new summaries. No edit history is retained.

## Work and limits

For `N` bytes in `L` leaves, setup scans `N` bytes once and makes `L - 1`
merges. The tree has `2L - 1` nodes, each with one summary. Storage for the
tree and raw bytes is `O(N + L)` plus the summaries and any replies the caller
keeps. Reading `value()` takes constant time and calls neither callback.

For an insertion of `m` bytes replacing any range, the total passed to `scan`
is at most **`m + 2,048` bytes**. At most two cut leaves contribute extra
bytes. Borrowing occurs only when the entire middle is under 256 bytes and
adds at most 1,024. The fixed-width path has the same bound because only
the two end leaves can extend beyond the write.

Tree work and merge count are `O(1 + log(1 + N / 256) + m / 256)`, excluding
callback bodies and reclamation. Byte copies and comparisons take `O(m + 1,024)`
work. AVL balance bounds the height logarithmically in the leaf count. A join
costs one plus the height difference and raises the larger height by at most
one. Along a split, joins with taller siblings can be charged to the height
gained, and the retained piece never exceeds its old height.

The cut widens as needed. Below the root the replacement subtree must hold
at least 256 bytes and the insertion must fit within the larger of the old
subtree size and 1,024. At old height `h` the combined size is then at most
`2 × 1,024 × 2^h` bytes. Packing needs at most `4 × 2^h` leaves. Two joins
bring the height to at most `h + 4`. The excess stays bounded by four on
ascent, so joins with shorter siblings cost constant work each. For taller
siblings the sum of height differences is bounded by the total height gain.

Large deletions can still take linear time to release discarded nodes in
CPython. Large summaries, expensive merges, cheap whole scans, small documents
or widespread rewrites can favor a direct rescan. Comparing a revised buffer
can read every incoming byte even when the actual change is tiny.

## Verification

Run `python3 -B check.py` with Python 3.10+ and the standard library. The
checks compare interleaved edits with full rescans, retain earlier replies,
verify cached summaries, sizes and balance, and check release on CPython. On a
98,304-byte input, a one-byte overwrite scans 768 bytes and makes seven
merges. Sending the entire buffer with one byte inserted inside a leaf scans
769 bytes and makes seven merges. Inserting 768 bytes at a leaf boundary in
the same test scans just the inserted bytes. Removing that block scans zero
bytes. These counts describe callback work in this test. Elapsed time depends
on the application and the edit stream.
