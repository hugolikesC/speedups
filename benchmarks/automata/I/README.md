# Counting line breaks in a source editor

Run `python3 -B -bb check.py` with Python 3.10 or newer. No packages or data
files are required. Each edit uses current byte offsets and replaces the
half-open interval from `start` to `stop`. The result describes the whole file.

```python
from workload import cases, special

_, transitions, costs, _ = cases(1)["source-lines"]
editor = special(b"one\r", transitions, costs)
assert editor.value() == (1, 1)
assert editor.replace(4, 4, b"\n") == (0, 1)
assert editor.replace(4, 4, b"x") == (0, 2)
assert editor.replace(4, 5, b"") == (0, 1)
```

## What the editor counts

The answer is `(pending_cr, breaks)`. A lone CR, a lone LF and a CRLF pair
each count once. State 1 means the last byte was CR. Its break is already
counted, but the editor still needs to know whether the next byte will
complete a CRLF. Appending LF in state 1 leaves the count unchanged.
There is no extra end-of-file charge. An editor with a visible empty final
row displays `breaks + 1` rows, including one row for an empty document.

| Byte | Next state | Cost from state 0 | Cost from state 1 |
| --- | ---: | ---: | ---: |
| CR (13) | 1 | 1 | 1 |
| LF (10) | 0 | 1 | 0 |
| All others | 0 | 0 | 0 |

The scanner treats arbitrary binary input the same way. UTF-8 decoding,
Unicode paragraph separators and soft wrapping are outside its scope.

## Specialist

The initial score is the raw CR count plus the raw LF count minus the CRLF
count. Pairs cannot overlap. To update the score, keep the left and right
neighbors of the selection fixed. For a nonempty selection, take its internal
score and subtract one for each CRLF formed across its edges. For an empty
selection, the contribution is minus one if the neighbors themselves form
a CRLF, zero otherwise. Adding this contribution to the separate prefix and
suffix scores gives the whole score. Those outer scores cancel when we
subtract the old contribution and add the replacement's contribution.
Inserting a single byte into an existing CRLF always adds exactly one break.

To keep a typing burst local, the editor stores an interior insertion in a
separate bytearray. The logical text is the prefix of the base buffer,
the insertion, then the untouched suffix. Edits within the insertion use its
own bytes and the two adjacent base bytes. The nonempty suffix keeps the last
byte in the base buffer. On leaving the insertion, the editor folds it into
the base once. There is no edit history.

Setup copies and scans the file in linear time. Reading the saved result takes
constant time. Counting examines the old and new spans plus their neighbors.
Typing at the end of the insertion takes amortized constant time per byte.
A cursor jump can force a copy, and a resize may shift the remaining text.
Worst-case edit time is linear in document plus replacement size. Storage
is linear in the live document. This specialist assumes the exact table above.

## Source and checks

The synthetic Python file contains RGB regression vectors from eight batches
with mixed line endings. Edits include typed comments, corrections, deletions
and two-part pastes through CRLF boundaries. A footer ends in CR during
further editing. Each stream has 88 edits and removes 707 bytes. The two
streams insert 24,454 and 26,884 bytes respectively. The totals below include
the initial file and all subsequent revisions.

| Seed | Initial bytes | Final bytes | Sum of lengths | Final answer |
| ---: | ---: | ---: | ---: | --- |
| 1 | 51,314 | 75,061 | 5,371,171 | (0, 1692) |
| 2 | 51,314 | 77,491 | 5,674,124 | (0, 1746) |

The checks compare updates with a plain table walker and a separate regular
expression that matches CRLF first. They cover all 512 transitions, both
entry states across short splits, edits at both ends, binary data, interleaved
editors and answers retained after discarding the editor.
