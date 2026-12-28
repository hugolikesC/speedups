# Line endings during editing

An editor shows the line endings in a Markdown notebook imported from eight
render logs. The files mix LF, CRLF and old-style CR. A reviewer edits status
fields, types and corrects short notes, removes placeholders and pastes tile
tables. The byte-level paste can preserve the CR and LF of an existing break
as the outer bytes of two new breaks. One partial paste is undone. The last
two keystrokes add CR and LF separately at the end of the file.

Run `python3 -B -bb check.py` with Python 3.10 or newer and the standard
library. `replace(start, stop, data)` uses current byte offsets, replacing
the half-open range `[start, stop)` and returning the whole file's summary.

```python
from workload import merge, scan, special

editor = special(b"A\r\nB", scan, merge)
assert editor.value() == (4, 0, 0, 1, False, False, False)
assert editor.replace(2, 2, b"Z") == (5, 1, 1, 0, False, False, False)
assert editor.replace(2, 3, b"\n\r") == (6, 0, 0, 2, False, False, False)
```

## What the tuple means

The first four integers give byte length, lone CR count, lone LF count and
CRLF count. Three flags tell whether the file starts with LF, ends with CR
or ends with LF. Add the three counts to get the number of line breaks.
An editor that displays a final empty row shows one more row than that.
Only bytes 13 and 10 have special meaning. No decoding is needed.

CRLF pairs cannot overlap. A scan counts them and subtracts that count
from both raw byte counts. For two nonempty pieces, concatenation creates
exactly one new pair if the left ends with CR and the right starts with LF.
Those two bytes were previously lone breaks. Subtract one from each lone
count and add one pair. Otherwise add the counts unchanged. Keep the first
flag from the left and both final flags from the right. The empty summary
acts as an identity, even between a CR and LF. This computes the summary of
concatenation, so merging is associative and order matters.

## Updating the whole answer

The specialist uses a bytearray with a gap at the last edit. It moves the gap
to the nearer edge of the selection, leaving the removed bytes contiguous.
Only the selected span and one surviving byte on either side can affect the
change in pair count. For each of the old and new spans, count the internal
pairs and the pairs across its two edges. For an empty span, count the single
possible pair between the neighbors. Subtract the old contribution from the
new one. Subtract that pair delta from each raw CR and LF delta to update
the lone counts. Reads of `value()` return the saved immutable tuple.

An interior insertion that exceeds the available gap reserves 1,024 extra
bytes. A gap over 2,048 bytes is discarded. Local typing usually touches
only the inserted bytes and their neighbors. Distant edits can copy the
intervening text, and resizing can shift a whole suffix. A single edit can
therefore cost linear time. The buffer and temporary slices require space
linear in the current document and the replacement. This method relies on
the two-byte CRLF rule and does not evaluate other summaries.

## Reproduction

Each `cases(seed)["mixed-endings"]` stream has 57 insertions, 22 deletions
and 8 replacements. The last column sums the initial length and all 87
updated lengths. No runtime was measured.

| Seed | Initial bytes | Removed | Inserted | Final bytes | All states |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | 126,622 | 450 | 12,279 | 138,451 | 11,508,075 |
| 2 | 126,664 | 445 | 9,950 | 136,169 | 11,600,117 |

The checks compare every answer with full rescans and a separate method
that replaces each CRLF with a neutral byte. They cover short split and
splice combinations, all byte values, cursor jumps, gap growth, every prefix
of a resized document, interleaved editors and retained answers.
