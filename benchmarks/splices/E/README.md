# Ordered summaries for editable bytes

`make(initial, scan, merge)` builds an independent editor. `value()` returns
the current summary. `replace(start, stop, data)` replaces a half-open range
of the current document and returns the summary of the entire result.
Offsets count bytes. Use plain `bytes` and valid offsets.

For example, count newline bytes after each change.

```python
from operator import add
from engine import make

text = make(b"red\nblue", lambda block: block.count(b"\n"), add)
assert text.value() == 1
assert text.replace(3, 4, b" / ") == 0
assert text.replace(0, 0, b"id\n") == 1
assert text.replace(0, 13, b"") == 0
```

The callbacks must be pure and total, with immutable results. For every
pair of byte strings, including empty ones, `merge(scan(x), scan(y))` must
represent `scan(x + y)`. Order matters. The editor passes summaries through
unchanged and accepts `None` as a result.

## How a jumping edit stays local

The leaves hold bytes and their summaries. Each branch holds cumulative
byte lengths for navigation and a small binary reduction tree over its
children. Pair adjacent intervals left to right and carry a lone tail up
unchanged. Each slot therefore summarizes a contiguous interval. By
associativity, the root always represents the full document.

A change inside one leaf updates just its path in each reduction tree.
An insertion at either end of a block of at least 512 bytes can reuse its
old summary and scan just the added bytes. A wider edit cuts the two
boundary paths and drops covered subtrees. Short nodes pool with a neighbor,
splitting evenly if needed. Combining two intact leaves can reuse both
summaries. These operations preserve byte order and restore equal leaf
depth. A unary root collapses. An empty document uses `scan(b"")`.

When both the old and new spans reach 2,048 bytes, the editor first skips
exactly matching leaf pieces at either end. The two matches cannot overlap.
This saves callbacks when a caller submits a whole rewrite with a small
change inside. Finding those matches may compare the entire span.

## Costs and limits

- Leaves target 1,024 bytes and hold 512 to 2,048 bytes, except that a
  single root leaf may be shorter. Branches have three to eight children,
  with two also allowed at the root. For `L` leaves and positive height
  `H`, `2 * 3**(H - 1) <= L <= 8**H`.
- Building uses one scan per leaf and `L - 1` merges. Reading the root
  costs constant time. A one-leaf update without a split or repair scans
  at most one block and needs at most `3 * H` path merges, plus at most
  one merge for an edge insertion.
- Splits and repairs can rebuild several branches, including a descent
  along a short fringe. Bulk insertions process all new blocks. Large
  deletions also release the discarded nodes. A full rewrite can cost
  as much work as a fresh build plus comparisons.
- Storage covers the current bytes and `O(L)` nodes and summary references.
  Each branch uses at most 16 reduction slots. Rebuilding can temporarily
  hold both old and new blocks. There is no edit log. Callback payloads
  and answers saved by the caller can take additional space.
- Small documents, cheap whole scans, expensive merges and summaries that
  copy their inputs can favor rescanning. The bounds on calls alone imply
  no elapsed-time advantage.

## Check

Run `python3 -B check.py` with Python 3.10 or newer. It compares two
interleaved editors with full rescans, checks saved answers and release,
and tests ordered opaque results and two different uses of `None`. On a
512 KiB document it checks that each of six scattered byte changes uses
one 1,024-byte scan and nine merges. Repeating the same change uses neither
callback.
