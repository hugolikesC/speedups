# Live manuscript counts

A writer revises a synthetic coastal journal. The edits repair spacing in
compound words, type descriptions one byte at a time, revise sentences,
paste dialogue and move two paragraphs to the front. Offsets address the
current document after all preceding edits.

## Counting rule

`scan(data)` returns `(byte_length, words, line_breaks, first, last)`. The
endpoints are integer byte values, including zero, or both `None` when empty.

A word is a maximal nonempty run outside ASCII whitespace, byte values
9 through 13 and 32. This is the rule used by `bytes.split()` without an
argument. Punctuation and non-ASCII bytes belong to words. The editor
never decodes text, so a split inside a UTF-8 character is valid. CR and
LF each count as one break, with CRLF together counting as one. Vertical
tab and form feed separate words without adding line breaks.

```python
from workload import merge, scan, special

editor = special(b"night watch\r\n", scan, merge)
assert editor.replace(5, 6, b"") == (12, 1, 1, 110, 10)
assert editor.value() == scan(b"nightwatch\r\n")
```

## Why merging works

The full scan translates separators to zero and word bytes to one. Each
zero-to-one transition starts a word, as does a one in the first position.

A run of k word bytes contains k − 1 adjacent pairs of word bytes.
Subtracting the number of these pairs from the number of word bytes
therefore counts words. Similarly, breaks equal the CR count plus the LF
count minus the count of CRLF pairs.

Concatenating nonempty pieces creates exactly one new pair. Add the counts,
subtract one word for two touching word bytes and subtract one break for a
CR followed by LF. Keep the two outer endpoints. The empty summary is the
identity. This gives the exact summary of concatenation, so every grouping
of the same pieces agrees.

## Direct editor

The specialist keeps a mutable byte buffer with a movable gap. For a splice
it subtracts the deleted piece's contribution and adds the inserted piece's
contribution. Each includes the corrections where that piece touches the
surviving text. An empty piece has just one possible correction, between
the surviving neighbors. A missing neighbor acts like an ASCII space. Only
one byte of context on either side is needed, even inside a long word.

For a cut removing at least half the text the editor rebuilds from the
survivors. With n original bytes, d removed and m inserted, count work is
O(1 + m + min(d, n − d)). For smaller cuts, equal-length overwrites keep
the gap in place. Other edits can move bytes over the distance to it.
Resizing the gap can copy the remaining document. The editor keeps at most
512 logical spare bytes, plus normal allocator capacity. Storage including
temporary slices is linear in document and edit size.

## Reproduction

Run `python3 -B -bb check.py` with Python 3.10 or newer. The checks compare
whole rescans with an independent word and break counter, exercise all
65,536 byte pairs, and test gap positions, arbitrary bytes, repeated reads
and retained replies across interleaved editors.

| Seed | Edits | Adjacent edits | Sum of document lengths | Final words |
| --- | ---: | ---: | ---: | ---: |
| 1 | 107 | 54 | 4,788,417 | 8,746 |
| 2 | 108 | 55 | 4,828,468 | 8,712 |

If an edit inserts m bytes at position p, the next edit counts as adjacent
when it starts at p + m. Each stream merges seven word pairs and splits 21
with standalone space insertions. This session favors clustered typing and
forward proofreading. Distant length changes can require more copying.
