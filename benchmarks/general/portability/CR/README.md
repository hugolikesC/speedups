# Contents page margin preview

While editing the margins of a printed table of contents, the user wants
to see the first entry that changes between one line and multiple lines.
The control moves in whole points. A wider drag produces a sequence of
one-point edits. The contents have their own page layout, so changing
these margins leaves the referenced body page numbers fixed.

Each row in reading order is a tuple of four integers. The fields are
outline level (0 to 2), measured section number width (0 to 36 points,
zero for unnumbered entries), positive title width in points and decimal
body page number (1 to 9,999). Each level indents 12 points. A printed
section number needs five points of space after it. The title and
right-aligned page number need at least 18 points between them for a dotted
leader. Tabular digits occupy six points each.

`project(row)` returns the minimum column width for one line. The wanted
key is the wider width of the two consecutive settings. Only entries
whose minimum equals this key change fit. For example, a level-one entry
with a six-point section number, a 100-point title and page 9 needs 147
points. Both a move from 146 to 147 and its reversal request 147.
`special(rows, requests)` builds a fresh dictionary of the earliest
zero-based index per minimum width. It returns a tuple in request order,
including repeats, with −1 for no change. Expected work is linear in rows
plus edits, with one dictionary entry per distinct minimum.

`cases(seed)` uses a local seeded random stream to generate synthetic
measurements and outlines. The ordinary case is a manual with 18 to 22
chapters. The user narrows a column by 56 to 68 points from a starting
width of 376 to 383 points, then backs off by 12 to 18 points. The adverse
case is a catalog with 24 to 29 chapters and a one-way drag. Short entries
fit throughout. Only long titles in the final appendix can change fit,
so a reading-order search encounters misses or late matches.

Measurements are fixed throughout each session. The preview does not
compute new line breaks within a wrapped title, paginate the contents
or change fonts. Run `python3 -B check.py` here with Python 3.10 or later
to compare both seeds and edge cases against direct fit tests at both
widths.
