# Longest unwrapped line

Each LF ends a line. Count every other byte, including CR and tab, as one.
The empty document has one empty line. A trailing LF adds an empty final
line. The result is `(first length, last length, maximum length, contains LF)`.
These lengths describe bytes, so they can differ from screen columns.

```python
from workload import merge, scan, special

index = special(scan, merge)
assert index.apply(b"pier\nlow tide\nfog") == (4, 3, 8, True)
assert index.apply(b"pier\nlow\ntide\nfog") == (4, 3, 4, True)
assert merge(scan(b"pier\nlo"), scan(b"w tide\nfog")) == (4, 3, 8, True)
```

`cases(seed)` returns one entry, `harbor-prose`, containing the two callbacks
and 57 complete snapshots. Each paragraph occupies a single line. Starting
with 136 synthetic harbor reports, each of eight rounds replaces a sentence,
inserts one to three sentences, removes one or two, joins adjacent paragraphs,
splits the longest paragraph halfway by sentence count, rewrites one paragraph
in each half, then replaces a section of 16 to 39 paragraphs. Each operation
produces a snapshot. Joining and splitting swap a space and an LF without
changing the document size. Ordered choices use a local seeded generator.

## Algorithms

`scan` splits at LF in linear time and space. `merge` takes constant time.
The only line crossing a cut combines the left tail with the right head.
The first line extends into the right part if the left part has no LF.
The last line extends into the left part if the right part has no LF.

The specialist computes the same fields directly. It caches exact blocks and
their maxima from one snapshot. All blocks start at line boundaries. Each
nonfinal block ends in LF and contains at least 4096 bytes. From the left it
matches complete nonfinal blocks. From the right it matches disjoint blocks
whose start still follows LF or is at offset zero. This check catches a
deleted separator even when every byte in the suffix matches.

If the gap spans 1 to 4095 bytes, the index includes the next block if present.
In the gap it cuts at the first LF that gives both the block and the remainder
at least 4096 bytes, taking the rest when no such cut exists. It searches each
new block for LF until the remaining bytes cannot beat its longest line.
No line crosses a block boundary, so the largest block maximum wins. Separate
searches find the first and last LF. With no LF all lengths equal the byte count.

Exact comparisons can read the entire input. Each update takes linear time
in the combined old and new sizes in the worst case and retains linear space
in the current size. Distant edits can force a rebuild of everything between
them. A single long line can make a block arbitrarily large.

Run the differential checks from this directory with CPython 3.10 or later.

```sh
python3 -B check.py
```
