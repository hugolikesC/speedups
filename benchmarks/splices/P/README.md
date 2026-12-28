# Menu layout after local edits

A food hall exports a plain-text menu to a printer with an 80-byte line
limit. In `cases(seed)["menu-layout"]`, an editor retires one dish at each
of 16 counters, pastes an unwrapped special, revises its wording or price
and wraps the description. Edits to the heading and pickup instructions
also change the first and last lines. Six edits touch the end of the file.

The editor needs the longest line after every splice to decide whether to
show a warning. Width counts bytes. Only LF separates lines. Tabs, CR and
each byte of a multibyte character count individually. The final line counts
even without a terminating LF. A trailing LF leaves an empty final line.
This measure is suitable for a byte limit and does not measure screen columns.

```python
from workload import cases, special

initial, scan, merge, edits = cases(1)["menu-layout"]
layout = special(initial, scan, merge)
warnings = [layout.value()[-1] > 80]
for start, stop, data in edits:
    warnings.append(layout.replace(start, stop, data)[-1] > 80)
print(sum(warnings))  # 48
```

## Combining pieces

`scan(data)` returns `(LF count, first width, last width, maximum width)`.
The empty document gives `(0, 0, 0, 0)`. The last line on the left joins the
first line on the right. Add their widths to get the joined width.

* Add the LF counts.
* Keep the first width of the left piece if it contains LF. Otherwise use
  the joined width. Apply the symmetric rule to the last width on the right.
* Take the maximum of both old maxima and the joined width. The joined
  line is at least as wide as each of the two lines it replaces.

For example, joining `b"abc\nab"` and `b"cde\nf"` gives `(2, 3, 1, 5)`.
These rules summarize concatenation exactly, so either grouping of three
pieces has the same result. Splits within a UTF-8 character work unchanged.

## Specialist

`special(initial, scan, merge)` keeps only line widths. It stores each width
plus one, including a virtual LF after the final line. Cumulative ends let
two binary searches locate any byte offset, including EOF. An offset on LF
belongs to the preceding line.

A splice keeps the prefix of the start line and the suffix of the stop
line. Add those lengths to the first and last inserted spans. Both additions
go to one span when the inserted text has no LF. Equal-length edits within
one line that introduce no LF leave the entire index unchanged.

Blocks hold 64–127 spans, with a smaller block allowed when it stands alone.
Repacking takes at most one extra neighbor. Setup scans the initial bytes.
Update cost is linear in the sum of inserted bytes, removed line spans
and block count, plus work on a bounded number of boundary lines. Reading
`value()` takes constant time. Retained storage scales with the current line
count. Many short lines increase index overhead. The editor must keep any
text it needs for display separately.

## Reproduction

Run `python3 -B check.py` with Python 3.10 or later. The checks use direct
byte counts and whole rescans, verify both merge associations and exercise
7,161 small splices and their inverses, arbitrary bytes and block boundaries.

| Seed | Edits | Bytes summed across 89 versions | Widest line | Versions over limit |
| --- | ---: | ---: | ---: | ---: |
| 1 | 88 | 1,388,027 | 110 | 48 |
| 2 | 88 | 1,390,280 | 112 | 48 |
