# Pocket reference pagination

A fixed-width reader needs the cursor position at the end of a text
fragment so it can lay out the next fragment. A page has ten rows of
24 cells. The input has already classified characters by their effect
on layout. Only the position within the current page matters. The reader
does not need the page number or rendered text.

## Rules

A cursor state is 25 times the zero-based row number plus the number of
cells used on that row, from 0 through 24. A full row stays current until
more text arrives. Advancing past row nine starts row zero on a new page.

| Code | Event | Effect |
|---|---|---|
| 0 | Glyph or space | Fill one cell, advancing first if the row is full |
| 1 | Tab | Fill blanks to the next multiple of four cells, starting a new row if full |
| 2 | Newline | Move to the start of the next row, even on an empty row |
| 3 | Explicit page break | Move to row zero with no cells used |

For example, state 247 has 22 cells used on the last row. A tab fills
the row and leaves state 249. A glyph then starts the next page at state
1. A newline after that glyph leaves state 25. A newline directly after
the tab would have left state 0.

## Generated fragments

Each seed produces 40 independent histories with varying starting cursors.
A fragment contains one to three sections. The first continues existing
text. Each later section starts with a page break and a title. The body
mixes paragraphs of 64 to 230 cells with short lists of tab-separated
labels and values. Blank lines separate blocks. Each body reaches a
target of 830 to 1,779 events and finishes the current block. Automatic
page transitions are frequent, while explicit breaks occur only between
sections.

## Manual implementation

`special` locates the last explicit page break inside each call. It splits
the remaining text at newlines and counts cells between tabs. The tab
grid repeats across physical rows because four divides 24. A terminated
line consumes its cell count rounded up to whole rows, with a minimum of
one. For a nonempty final line, dividing one less than the cell count by
24 gives the number of wraps and the last occupied column. The row number
wraps modulo ten.

The reverse search and split can each inspect the entire history. Splitting
creates temporary byte strings and lists proportional to the remaining
text in the worst case. The arithmetic assumes the fixed layout rules
above. Proportional fonts, word wrapping and page numbering would require
additional information.

Run `python3 -B check.py` in this directory with Python 3.10 or newer.
It checks the table against individual cell movements and compares complete
ordered answers with chronological replay.
